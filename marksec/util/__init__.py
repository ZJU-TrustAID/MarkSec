from importlib import import_module

_LAZY_EXPORTS = {
    'LLMClient': ('marksec.util.llm', 'LLMClient'),
    'DeepSeekAPI': ('marksec.util.llm', 'DeepSeekAPI'),
    'OpenAIAPI': ('marksec.util.llm', 'OpenAIAPI'),
    'QualityOracle': ('marksec.util.eval', 'QualityOracle'),
    'GrammarCorrector': ('marksec.util.eval', 'GrammarCorrector'),
    'ChatFormatter': ('marksec.util.data', 'ChatFormatter'),
    'load_config_file': ('marksec.util.data', 'load_config_file'),
    'load_json_as_list': ('marksec.util.data', 'load_json_as_list'),
    'create_directory_for_file': ('marksec.util.data', 'create_directory_for_file'),
    'normalize_quotes': ('marksec.util.data', 'normalize_quotes'),
    'set_seed': ('marksec.util.env', 'set_seed'),
    'get_best_free_gpu': ('marksec.util.env', 'get_best_free_gpu'),
    'resolve_model_path': ('marksec.util.env', 'resolve_model_path'),
    'resolve_project_path': ('marksec.util.env', 'resolve_project_path'),
    'extract_model_name': ('marksec.util.env', 'extract_model_name'),
    'configure_models_root': ('marksec.util.env', 'configure_models_root'),
    'get_project_root': ('marksec.util.env', 'get_project_root'),
    'setup_logger': ('marksec.util.log', 'setup_logger'),
    'get_logger': ('marksec.util.log', 'get_logger'),
    'DatabaseManager': ('marksec.util.db', 'DatabaseManager'),
}


def __getattr__(name):
    if name in _LAZY_EXPORTS:
        module_name, attr_name = _LAZY_EXPORTS[name]
        value = getattr(import_module(module_name), attr_name)
        globals()[name] = value
        return value
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')


__all__ = [
    'LLMClient',
    'DeepSeekAPI',
    'OpenAIAPI',
    'QualityOracle',
    'GrammarCorrector',
    'ChatFormatter',
    'load_config_file',
    'load_json_as_list',
    'create_directory_for_file',
    'normalize_quotes',
    'set_seed',
    'get_best_free_gpu',
    'resolve_model_path',
    'resolve_project_path',
    'extract_model_name',
    'configure_models_root',
    'get_project_root',
    'setup_logger',
    'get_logger',
    'DatabaseManager',
]
