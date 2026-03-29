#pragma once

#include "windows.h"

typedef struct _MINIDUMP_EXCEPTION_INFORMATION
{
    DWORD ThreadId;
    PEXCEPTION_POINTERS ExceptionPointers;
    BOOL ClientPointers;
} MINIDUMP_EXCEPTION_INFORMATION;

enum
{
    MiniDumpNormal = 0
};

inline BOOL MiniDumpWriteDump(HANDLE, DWORD, HANDLE, int, MINIDUMP_EXCEPTION_INFORMATION*, void*, void*)
{
    return FALSE;
}
