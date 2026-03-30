#ifndef JSONTOPTXDLL_H
#define JSONTOPTXDLL_H

#include "JsonToPtxDll_global.h"
#include <string>

extern "C"
{

    Q_DECL_EXPORT int JsonToPtxDllApp(const char* file_path);
    Q_DECL_EXPORT int test(const char* file_path );

}
#endif // JSONTOPTXDLL_H
