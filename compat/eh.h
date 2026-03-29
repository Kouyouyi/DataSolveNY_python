#pragma once

typedef void (*_se_translator_function)(unsigned int, void*);

inline _se_translator_function _set_se_translator(_se_translator_function fn)
{
    return fn;
}
