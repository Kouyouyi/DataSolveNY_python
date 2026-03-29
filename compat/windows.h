#pragma once

#include <algorithm>
#include <chrono>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <math.h>
#include <string>
#include <sys/stat.h>
#include <sys/types.h>
#include <thread>

#ifndef __declspec
#define __declspec(x)
#endif

#ifndef __stdcall
#define __stdcall
#endif

#ifndef WINAPI
#define WINAPI
#endif

typedef void* HANDLE;
typedef void* HMODULE;
typedef void* LPVOID;
typedef const void* LPCVOID;
typedef void* PVOID;
typedef char* LPSTR;
typedef const char* LPCSTR;
typedef char* LPTSTR;
typedef const char* LPCTSTR;
typedef unsigned char BYTE;
typedef std::uint16_t WORD;
typedef std::uint32_t DWORD;
typedef std::uint64_t DWORD64;
typedef std::uint32_t UINT;
typedef std::uint64_t UINT64;
typedef std::uint16_t UINT16;
typedef std::uint32_t UINT32;
typedef std::uint8_t UINT8;
typedef std::int16_t INT16;
typedef std::int32_t INT32;
typedef std::int64_t INT64;
typedef int BOOL;
typedef long LONG;
typedef unsigned long ULONG;
typedef std::uintptr_t ULONG_PTR;

#define fork fork_state

struct _EXCEPTION_POINTERS {};
typedef _EXCEPTION_POINTERS EXCEPTION_POINTERS;
typedef EXCEPTION_POINTERS* PEXCEPTION_POINTERS;
struct CONTEXT {};
typedef CONTEXT* PCONTEXT;

#ifndef TRUE
#define TRUE 1
#endif

#ifndef FALSE
#define FALSE 0
#endif

#ifndef MAX_PATH
#define MAX_PATH 4096
#endif

#ifndef MAX_COMPUTERNAME_LENGTH
#define MAX_COMPUTERNAME_LENGTH 256
#endif

template <typename T, typename U>
inline auto min(T a, U b) -> decltype((a < b) ? a : b)
{
    return (a < b) ? a : b;
}

template <typename T, typename U>
inline auto max(T a, U b) -> decltype((a > b) ? a : b)
{
    return (a > b) ? a : b;
}

#ifndef STD_OUTPUT_HANDLE
#define STD_OUTPUT_HANDLE ((DWORD)-11)
#endif

#ifndef SW_HIDE
#define SW_HIDE 0
#endif

#ifndef INVALID_HANDLE_VALUE
#define INVALID_HANDLE_VALUE ((HANDLE)(intptr_t)-1)
#endif

#ifndef _SH_DENYWR
#define _SH_DENYWR 0
#endif

#ifndef SH_DENYWR
#define SH_DENYWR 0
#endif

#define CopyMemory std::memcpy
#define ZeroMemory(ptr, size) std::memset((ptr), 0, (size))

inline HANDLE GetCurrentProcess() { return nullptr; }
inline WORD GetCurrentProcessId() { return 0; }
inline HANDLE GetCurrentThread() { return nullptr; }
inline DWORD GetCurrentThreadId() { return 0; }

inline void Sleep(unsigned int ms)
{
    std::this_thread::sleep_for(std::chrono::milliseconds(ms));
}

inline FILE* _fsopen(const char* path, const char* mode, int)
{
    return std::fopen(path, mode);
}

inline int CreateDirectoryA(const char* path, void*)
{
    if (::mkdir(path, 0777) == 0 || errno == EEXIST)
    {
        return 1;
    }
    return 0;
}

inline int DeleteFileA(const char* path)
{
    return std::remove(path) == 0;
}

inline int CopyFileA(const char* existing_path, const char* new_path, int fail_if_exists)
{
    if (fail_if_exists)
    {
        struct stat st {};
        if (::stat(new_path, &st) == 0)
        {
            return 0;
        }
    }

    FILE* src = std::fopen(existing_path, "rb");
    if (src == nullptr)
    {
        return 0;
    }

    FILE* dst = std::fopen(new_path, "wb");
    if (dst == nullptr)
    {
        std::fclose(src);
        return 0;
    }

    char buffer[64 * 1024];
    bool ok = true;
    while (true)
    {
        size_t read_count = std::fread(buffer, 1, sizeof(buffer), src);
        if (read_count > 0 && std::fwrite(buffer, 1, read_count, dst) != read_count)
        {
            ok = false;
            break;
        }
        if (read_count < sizeof(buffer))
        {
            if (std::ferror(src) != 0)
            {
                ok = false;
            }
            break;
        }
    }

    if (std::fflush(dst) != 0)
    {
        ok = false;
    }

    if (std::fclose(dst) != 0)
    {
        ok = false;
    }
    std::fclose(src);

    if (!ok)
    {
        std::remove(new_path);
        return 0;
    }
    return 1;
}

inline HANDLE GetStdHandle(DWORD)
{
    return nullptr;
}

inline BOOL WriteConsoleA(HANDLE, const void* buffer, DWORD len, DWORD*, void*)
{
    return std::fwrite(buffer, 1, len, stdout) == len;
}

inline LONG SetUnhandledExceptionFilter(LONG (WINAPI*)(PEXCEPTION_POINTERS))
{
    return 0;
}
