import os

services_dir = r'F:\LoveAI_Portable\LoveAI-v2\services'
orphans = [
    'action_panel.py', 'adversarial_engine.py', 'affection_engine.py', 'affection_reasoning.py',
    'aita_diagnosis.py', 'auth_helper.py', 'auto_strategy_pipeline.py', 'backup_service.py',
    'baseline_surprise.py', 'boost_glide_planner.py', 'calibration_runner.py', 'character_file_renderer.py',
    'chat_importer.py', 'chinese_eot.py', 'codex_adaptation.py', 'combination_playbook.py',
    'commitment_model.py', 'commitment_tracker.py', 'confidence_cap.py', 'config_service.py',
    'consensus_signal.py', 'consult_engine.py', 'cycle_service.py', 'data_pool.py',
    'deception_detector.py', 'decision_contract.py', 'desktop_ai_connector.py', 'digital_human.py',
    'edge_tts_service.py', 'emotion_analyzer.py', 'feedback_service.py', 'fight_record_service.py',
    'financial_analyzer.py', 'free_channel_catalog.py', 'free_key_channels.py', 'free_router_kernel.py',
    'game_system.py', 'hf_ssh_channel.py', 'interaction_rhythm.py', 'jev_judge.py',
    'level_clearing.py', 'llm_gateway.py', 'llm_providers.py', 'local_ai_scanner.py',
    'local_model_manager.py', 'manipulation_coach.py', 'medal_service.py', 'memory_gate.py',
    'memory_service.py', 'milestone_task_templates.py', 'model_version_manager.py', 'mood_service.py',
    'next_step_predictor.py', 'no_reply_detector.py', 'nontext_analysis.py', 'nontext_processing.py',
    'ocr_service.py', 'output_normalizer.py', 'pattern_library.py', 'persona_analyzer.py',
    'persona_simulator.py', 'personality_strategy.py', 'pet_animator.py', 'plugin_service.py',
    'portrait_generator.py', 'portrait_service.py', 'proactive_outreach.py', 'progressive_probe.py',
    'proxy_service.py', 'psych_catalog.py', 'psychology_laws.py', 'rag_service.py',
    'realtime_digital_human.py', 'refusal_downgrade.py', 'relation_metrics.py', 'relationship_complexity.py',
    'safety_filter.py', 'scam_patterns.py', 'script_library.py', 'six_layer_persona.py',
    'smart_turn.py', 'speech_service.py', 'startup_probe.py', 'stats_service.py',
    'strategy_advisor.py', 'strategy_utility.py', 'stress_attribution.py', 'stt_service.py',
    'style_learner.py', 'superstition_playalong.py', 'suspicion_chain.py', 'task_engine.py',
    'training_engine.py', 'tts_providers.py', 'tutorial_engine.py', 'twin_sim_pipeline.py',
    'user_ability.py', 'voice_pipeline.py', 'web_search_service.py', 'wechat_access_manager.py',
    'wechat_advanced_reader.py', 'wechat_cache_reader.py', 'wechat_config_parser.py', 'wechat_db_decryptor.py',
    'wechat_db_reader.py', 'wechat_importer.py', 'wechat_key_controller.py', 'wechat_key_extractor.py',
    'wechat_mobile_reader.py', 'wechat_system_reader.py', 'wechat_vision_monitor.py',
]

# 分类
categories = {
    '微信采集': [f for f in orphans if f.startswith('wechat_')],
    '游戏/成就': [f for f in orphans if f in ['game_system.py', 'medal_service.py', 'task_engine.py', 'level_clearing.py', 'milestone_task_templates.py', 'mood_service.py']],
    '策略/分析': [f for f in orphans if 'strategy' in f or 'persona' in f or 'relation' in f or 'affection' in f or 'emotion' in f or 'deception' in f or 'suspicion' in f],
    'LLM/路由': [f for f in orphans if 'free_' in f or 'llm_' in f or 'local_' in f or 'router' in f or 'model_' in f],
    '语音/桌宠': [f for f in orphans if 'voice' in f or 'tts' in f or 'stt' in f or 'pet_' in f or 'digital_human' in f or 'speech' in f],
    '其他工具': [],
}

assigned = set()
for cat, files in categories.items():
    assigned.update(files)
categories['其他工具'] = [f for f in orphans if f not in assigned]

print('=== 孤儿模块分类 ===')
for cat, files in categories.items():
    print(f'\n【{cat}】{len(files)}个')
    for f in files:
        size = os.path.getsize(os.path.join(services_dir, f))
        print(f'  {f} ({size//1024}KB)')
