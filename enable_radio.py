def enable_radio():
    changed=False
    import ctypes as c
    from ctypes import wintypes as w
    api=c.windll.wlanapi
    h=w.HANDLE()
    v=w.DWORD()
    def checked(code):
        if code: raise c.WinError(code)
    checked(api.WlanOpenHandle(2,None,c.byref(v),c.byref(h)))
    ptr=c.c_void_p()
    try:
        checked(api.WlanEnumInterfaces(h,None,c.byref(ptr)))
        if w.DWORD.from_address(ptr.value).value!=1: raise RuntimeError('Expected one WLAN adapter')
        guid=c.c_void_p(ptr.value+8)
        size=w.DWORD()
        data=c.c_void_p()
        checked(api.WlanQueryInterface(h,guid,4,None,c.byref(size),c.byref(data),None))
        try:
            count=w.DWORD.from_address(data.value).value
            assert 0<count<=64 and size.value>=4+12*count
            for i in range(count):
                idx,soft,hard=(w.DWORD*3).from_address(data.value+4+12*i)
                if soft==2 and hard==1:
                    state=(w.DWORD*3)(idx,1,0)
                    checked(api.WlanSetInterface(h,guid,4,12,c.byref(state),None))
                    changed=True
        finally: api.WlanFreeMemory(data)
    finally:
        if ptr.value: api.WlanFreeMemory(ptr)
        api.WlanCloseHandle(h,None)
    return changed
