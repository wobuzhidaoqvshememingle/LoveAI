import sys
sys.path.insert(0, '.')

# 模拟 service_facade 的模块注册
ALL_SERVICE_MODULES = [
    "game_system", "medal_service", "task_engine", "level_clearing",
    "milestone_task_templates", "mood_service",
    "persona_analyzer", "persona_simulator", "personality_strategy",
    "strategy_advisor", "strategy_utility", "affection_engine",
    "affection_reasoning", "relation_metrics", "relationship_complexity",
    "emotion_analyzer", "deception_detector", "suspicion_chain",
    "next_step_predictor", "adversarial_engine", "boost_glide_planner",
    "consult_engine", "commitment_model", "commitment_tracker",
    "combination_playbook", "manipulation_coach",
    "memory_service", "memory_gate", "rag_service", "script_library",
    "psychology_laws", "psych_catalog", "pattern_library", "data_pool",
    "wechat_importer", "wechat_db_reader", "wechat_db_decryptor",
    "wechat_key_extractor", "wechat_key_controller", "wechat_config_parser",
    "wechat_cache_reader", "wechat_system_reader", "wechat_access_manager",
    "wechat_vision_monitor", "wechat_advanced_reader", "wechat_mobile_reader",
    "safety_filter", "output_normalizer", "refusal_downgrade",
    "scam_patterns", "superstition_playalong", "aita_diagnosis",
    "llm_gateway", "llm_providers", "free_router_kernel",
    "free_key_channels", "free_channel_catalog", "local_ai_scanner",
    "local_model_manager", "model_version_manager", "desktop_ai_connector",
    "web_search_service", "proxy_service", "hf_ssh_channel",
    "speech_service", "stt_service", "edge_tts_service", "tts_providers",
    "voice_pipeline", "pet_animator", "digital_human", "realtime_digital_human",
    "character_file_renderer", "portrait_generator", "portrait_service",
    "action_panel", "interaction_rhythm", "smart_turn", "chinese_eot",
    "chat_importer", "config_service", "backup_service", "plugin_service",
    "stats_service", "feedback_service", "proactive_outreach",
    "baseline_surprise", "consensus_signal", "decision_contract",
    "confidence_cap", "calibration_runner", "cycle_service",
    "nontext_analysis", "nontext_processing", "ocr_service",
    "user_ability", "tutorial_engine", "training_engine",
    "twin_sim_pipeline", "style_learner", "stress_attribution",
    "jev_judge", "codex_adaptation", "auto_strategy_pipeline",
    "fight_record_service", "chat_assist",
]

import importlib

available = []
unavailable = []

for name in ALL_SERVICE_MODULES:
    try:
        mod = importlib.import_module(f"services.{name}")
        available.append(name)
    except Exception as e:
        unavailable.append((name, str(e)[:60]))

print(f'总模块数：{len(ALL_SERVICE_MODULES)}')
print(f'可用：{len(available)}')
print(f'不可用：{len(unavailable)}')
print()
print('=== 不可用模块 ===')
for name, err in unavailable:
    print(f'  {name}: {err}')
