#!/usr/bin/env python3
"""
免费Token管理：OpenRouter免费模型发现、验证与维护工具。
核心设计：fail-closed安全（不确定就拒绝）、严格免费定义、缓存24小时过期、原子写入。
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import urllib.error
import urllib.request

API = 'https://openrouter.ai/api/v1'
CACHE_DIR = Path.home() / '.freetoken'
CACHE = CACHE_DIR / 'free_models.json'

PARAM_RE = re.compile(r'(?<!\d)(\d+(?:\.\d+)?)\s*[bB](?![a-zA-Z])')


def request(url, key=None, payload=None, timeout=20):
    """HTTP请求封装"""
    headers = {'User-Agent': 'FreeToken-Manager/1.0', 'Accept': 'application/json'}
    if key:
        headers['Authorization'] = 'Bearer ' + key
    if payload is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(
        url, headers=headers,
        data=json.dumps(payload).encode() if payload is not None else None
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def zero(value):
    """检查价格是否为0"""
    try:
        return float(value) == 0
    except (ValueError, TypeError):
        return False


def is_free(model):
    """
    严格免费定义：
    prompt和completion必须为0，request/input_cache_read/input_cache_write如果存在也必须为0。
    任何一项不为0都不算免费。
    """
    p = model.get('pricing') or {}
    if not (zero(p.get('prompt')) and zero(p.get('completion'))):
        return False
    return all(zero(p[k]) for k in ('request', 'input_cache_read', 'input_cache_write') if k in p)


def get_parameters_billion(model):
    """
    从total_parameters字段获取参数量（单位：B）。
    不从模型名字猜，描述性字符串不算数。
    """
    direct = model.get('total_parameters') or model.get('parameter_count')
    if isinstance(direct, (int, float)) and direct >= 1e9:
        return direct / 1e9
    return None


def is_eligible(model):
    """合格池条件：免费 + 支持tools + 参数量>=100B"""
    if not is_free(model):
        return False
    supported = model.get('supported_parameters') or []
    if 'tools' not in supported:
        return False
    params = get_parameters_billion(model)
    return params is not None and params >= 100


def discover():
    """扫描所有模型，三态分类"""
    raw = request(API + '/models')
    entries = raw.get('data', [])
    
    free_models = [m for m in entries if is_free(m)]
    qualifying = [m for m in free_models if is_eligible(m)]
    pending = [
        m for m in free_models
        if 'tools' in (m.get('supported_parameters') or [])
        and get_parameters_billion(m) is None
    ]
    
    return {
        'checked_at': dt.datetime.now(dt.timezone.utc).isoformat(),
        'eligible': [
            {
                'id': m['id'],
                'context_length': m.get('context_length'),
                'parameters_b': get_parameters_billion(m)
            }
            for m in qualifying
        ],
        'needs_parameter_verification': [
            {
                'id': m['id'],
                'context_length': m.get('context_length')
            }
            for m in pending
        ],
        'free_ids': sorted(m['id'] for m in free_models),
        'free_count': len(free_models),
        'eligible_count': len(qualifying),
        'pending_count': len(pending)
    }


class NotFreeError(RuntimeError):
    """模型ID无法验证为免费时抛出。绝不在不确定时探测。"""
    pass


def get_free_ids():
    """
    获取验证过的免费模型ID集合。
    缓存超过24小时或不存在时自动重新扫描。
    过期的缓存绝不能用来授权调用。
    """
    report = None
    if CACHE.exists():
        try:
            report = json.loads(CACHE.read_text())
            age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(report['checked_at'])
            if age > dt.timedelta(hours=24) or 'free_ids' not in report:
                report = None
        except (ValueError, KeyError):
            report = None
    
    if report is None:
        report = discover()
        atomic_json(CACHE, report)
    
    return set(report.get('free_ids', []))


def resolve_free_model(requested_id):
    """
    fail-closed解析用户输入的模型ID为验证过的免费ID。
    - 精确匹配最新扫描的免费ID → 直接用
    - 缺少:free后缀，但加了后缀是免费的 → 自动纠正 + 大声警告
    - 其他情况 → 抛出异常，拒绝调用
    """
    requested = (requested_id or '').strip()
    known = get_free_ids()
    
    if requested in known:
        return requested
    
    suffixed = requested if requested.endswith(':free') else requested + ':free'
    if suffixed in known:
        print(
            f'WARNING: "{requested}" 不是验证过的免费模型ID；'
            f'改用验证过的免费ID "{suffixed}"。'
            f'直接调用 "{requested}" 会用到付费版本！',
            file=sys.stderr
        )
        return suffixed
    
    raise NotFreeError(
        f'"{requested}" 不是验证过的免费OpenRouter模型ID。'
        f'拒绝探测：调用它可能产生费用。'
        f'请使用最新扫描报告里的精确ID。'
    )


def probe(model_id, api_key):
    """探测模型是否真的可用，发一个PONG测试"""
    try:
        result = request(
            API + '/chat/completions',
            api_key,
            {
                'model': model_id,
                'messages': [{'role': 'user', 'content': 'Reply PONG'}],
                'max_tokens': 64
            },
            timeout=35
        )
        if result.get('error'):
            return {'ok': False, 'error': str(result['error'])[:300]}
        return {'ok': bool(result.get('choices')), 'error': None}
    except urllib.error.HTTPError as exc:
        status = exc.code
        if status == 429:
            return {'ok': False, 'http_status': 429, 'error': '临时限流，等一会重试', 'retryable': True}
        elif status == 402:
            return {'ok': False, 'http_status': 402, 'error': '免费额度用完，今日不可用', 'retryable': False}
        else:
            return {'ok': False, 'http_status': status, 'error': str(exc), 'retryable': False}
    except (OSError, ValueError) as exc:
        return {'ok': False, 'error': str(exc)[:300], 'retryable': True}


def atomic_json(path, data):
    """原子写入JSON：临时文件 → fsync → rename，防止写一半崩溃"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        os.chmod(name, 0o600)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def print_status():
    """打印当前缓存状态"""
    if CACHE.exists():
        report = json.loads(CACHE.read_text())
        print(f"扫描时间: {report.get('checked_at', '未知')}")
        print(f"免费模型总数: {report.get('free_count', 0)}")
        print(f"合格池（≥100B+tools）: {report.get('eligible_count', 0)}")
        print(f"待验证池（参数量未知）: {report.get('pending_count', 0)}")
        print()
        print("=== 合格池模型 ===")
        for m in report.get('eligible', []):
            print(f"  - {m['id']} ({m.get('parameters_b', '?')}B, 上下文{m.get('context_length', '?')})")
        print()
        print("=== 待验证池模型 ===")
        for m in report.get('needs_parameter_verification', []):
            print(f"  - {m['id']} (上下文{m.get('context_length', '?')})")
    else:
        print('缓存不存在，请先运行 scan')


def main():
    parser = argparse.ArgumentParser(description='免费Token管理：OpenRouter免费模型发现与维护')
    parser.add_argument('command', choices=['scan', 'status', 'probe', 'list-free'])
    parser.add_argument('--model', help='要探测的精确OpenRouter模型ID')
    parser.add_argument('--dry-run', action='store_true', help='只扫描不写入缓存')
    args = parser.parse_args()
    
    if args.command == 'status':
        print_status()
        return
    
    if args.command == 'list-free':
        free_ids = get_free_ids()
        print(f"验证过的免费模型（共{len(free_ids)}个）：")
        for mid in sorted(free_ids):
            print(f"  {mid}")
        return
    
    if args.command == 'probe':
        if not args.model:
            parser.error('probe 需要 --model 参数')
        api_key = os.getenv('OPENROUTER_API_KEY')
        if not api_key:
            parser.error('probe 需要设置 OPENROUTER_API_KEY 环境变量')
        try:
            model = resolve_free_model(args.model)
        except NotFreeError as exc:
            print(f'错误: {exc}', file=sys.stderr)
            return 2
        print(f"探测模型: {model}")
        result = probe(model, api_key)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get('ok') else 1
    
    # scan
    print("正在扫描OpenRouter免费模型...")
    report = discover()
    
    if not args.dry_run:
        atomic_json(CACHE, report)
        print(f"缓存已写入: {CACHE}")
    
    print()
    print(f"免费模型总数: {report['free_count']}")
    print(f"合格池（≥100B+tools）: {report['eligible_count']}")
    print(f"待验证池（参数量未知）: {report['pending_count']}")
    print()
    print("=== 合格池模型 ===")
    for m in report['eligible']:
        print(f"  - {m['id']} ({m.get('parameters_b', '?')}B)")
    print()
    print("=== 待验证池模型 ===")
    for m in report['needs_parameter_verification']:
        print(f"  - {m['id']}")
    
    print()
    print("提示：配置每天早上8点的定时任务：")
    print(f"  0 8 * * * /usr/bin/python3 {Path(__file__).absolute()} scan")


if __name__ == '__main__':
    raise SystemExit(main())
