"""Windows process/mutex primitives. No model-specific code."""
import ctypes,os
from ctypes import wintypes as W
def alive(pid):
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=W.HANDLE;k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];h=k.OpenProcess(0x1000,False,pid)
 if not h:return False
 code=W.DWORD();k.GetExitCodeProcess.argtypes=[W.HANDLE,ctypes.POINTER(W.DWORD)];ok=k.GetExitCodeProcess(h,ctypes.byref(code));k.CloseHandle.argtypes=[W.HANDLE];k.CloseHandle(h);return bool(ok and code.value==259)
class KillChildrenJob:
 def __init__(self):
  class Basic(ctypes.Structure):_fields_=[('PerProcessUserTimeLimit',ctypes.c_int64),('PerJobUserTimeLimit',ctypes.c_int64),('LimitFlags',W.DWORD),('MinimumWorkingSetSize',ctypes.c_size_t),('MaximumWorkingSetSize',ctypes.c_size_t),('ActiveProcessLimit',W.DWORD),('Affinity',ctypes.c_size_t),('PriorityClass',W.DWORD),('SchedulingClass',W.DWORD)]
  class IO(ctypes.Structure):_fields_=[(n,ctypes.c_uint64) for n in ['ReadOperationCount','WriteOperationCount','OtherOperationCount','ReadTransferCount','WriteTransferCount','OtherTransferCount']]
  class Extended(ctypes.Structure):_fields_=[('BasicLimitInformation',Basic),('IoInfo',IO),('ProcessMemoryLimit',ctypes.c_size_t),('JobMemoryLimit',ctypes.c_size_t),('PeakProcessMemoryUsed',ctypes.c_size_t),('PeakJobMemoryUsed',ctypes.c_size_t)]
  self.k=ctypes.WinDLL('kernel32',use_last_error=True);self.k.CreateJobObjectW.argtypes=[ctypes.c_void_p,W.LPCWSTR];self.k.CreateJobObjectW.restype=W.HANDLE;self.k.SetInformationJobObject.argtypes=[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD];self.k.AssignProcessToJobObject.argtypes=[W.HANDLE,W.HANDLE];self.k.CloseHandle.argtypes=[W.HANDLE];self.h=self.k.CreateJobObjectW(None,None)
  if not self.h:raise ctypes.WinError(ctypes.get_last_error())
  info=Extended();info.BasicLimitInformation.LimitFlags=0x2000
  if not self.k.SetInformationJobObject(self.h,9,ctypes.byref(info),ctypes.sizeof(info)):self.close();raise ctypes.WinError(ctypes.get_last_error())
 def attach(self,child):
  if not self.k.AssignProcessToJobObject(self.h,W.HANDLE(int(child._handle))):
   error=ctypes.WinError(ctypes.get_last_error());child.kill();child.wait();raise error
 def close(self):
  if self.h:self.k.CloseHandle(self.h);self.h=None

class NamedMutex:
 def __init__(self,name,timeout_ms=10000):self.name=name;self.timeout=timeout_ms;self.h=None;self.owned=False
 def __enter__(self):
  self.k=ctypes.WinDLL('kernel32',use_last_error=True);self.k.CreateMutexW.argtypes=[ctypes.c_void_p,W.BOOL,W.LPCWSTR];self.k.CreateMutexW.restype=W.HANDLE;self.k.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD];self.k.ReleaseMutex.argtypes=[W.HANDLE];self.k.CloseHandle.argtypes=[W.HANDLE];self.h=self.k.CreateMutexW(None,False,self.name)
  if not self.h:raise ctypes.WinError(ctypes.get_last_error())
  result=self.k.WaitForSingleObject(self.h,self.timeout)
  if result not in (0,0x80):self.k.CloseHandle(self.h);self.h=None;raise TimeoutError(self.name)
  self.owned=True;return self
 def __exit__(self,*args):
  if self.owned:self.k.ReleaseMutex(self.h)
  if self.h:self.k.CloseHandle(self.h)
  self.h=None;self.owned=False

def process_stamp(pid):
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE;k.GetProcessTimes.argtypes=[W.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p];k.CloseHandle.argtypes=[W.HANDLE];h=k.OpenProcess(0x1000,False,int(pid))
 if not h:return None
 times=[ctypes.c_uint64() for _ in range(4)];ok=k.GetProcessTimes(h,*[ctypes.byref(q) for q in times]);k.CloseHandle(h);return int(times[0].value) if ok else None

def physical_memory_gib():
 class Memory(ctypes.Structure):_fields_=[('length',W.DWORD),('load',W.DWORD)]+[(n,ctypes.c_uint64) for n in ['total','available','page_total','page_available','virtual_total','virtual_available','extended']]
 m=Memory();m.length=ctypes.sizeof(m)
 if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise ctypes.WinError()
 return m.total/2**30,m.available/2**30

def resident_gib(pid):
 class Counters(ctypes.Structure):_fields_=[('cb',W.DWORD),('faults',W.DWORD)]+[(n,ctypes.c_size_t) for n in ['peak','working','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile']]
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE;k.CloseHandle.argtypes=[W.HANDLE];h=k.OpenProcess(0x1010,False,int(pid))
 if not h:return 0.
 c=Counters();c.cb=ctypes.sizeof(c);p=ctypes.WinDLL('psapi',use_last_error=True);p.GetProcessMemoryInfo.argtypes=[W.HANDLE,ctypes.c_void_p,W.DWORD];ok=p.GetProcessMemoryInfo(h,ctypes.byref(c),c.cb);k.CloseHandle(h);return c.working/2**30 if ok else 0.
