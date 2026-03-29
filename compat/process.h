#pragma once

#include <cstdint>
#include <thread>

inline uintptr_t _beginthreadex(
    void*,
    unsigned,
    unsigned int (__stdcall *start_address)(void*),
    void* arglist,
    unsigned,
    unsigned int* thrdaddr)
{
    std::thread t([start_address, arglist]() {
        start_address(arglist);
    });
    t.detach();
    if (thrdaddr != nullptr)
    {
        *thrdaddr = 1;
    }
    return 1;
}
