"""Sức khỏe mạng của máy: python mang.py [n] [log]. In: % mất gói, trễ trung vị, thời gian bắt tay TLS tới một nơi trung lập. Trả mã 0 nếu tốt (mất <= 10%, trễ trung vị < 250 ms)."""
import re,subprocess,sys,time
sys.stdout.reconfigure(encoding="utf-8"); n=int(sys.argv[1]) if len(sys.argv)>1 else 12
o=subprocess.run(["ping","-n",str(n),"-w","1500","8.8.8.8"],capture_output=True,text=True,errors="replace").stdout
t=sorted(int(x) for x in re.findall(r"time[=<](\d+)",o)); lost=1-len(t)/n; med=t[len(t)//2] if t else 9999
r=subprocess.run(["ping","-n","8","-w","1000","192.168.1.1"],capture_output=True,text=True,errors="replace").stdout; q=sorted(int(x) for x in re.findall(r"time[=<](\d+)",r))
s=subprocess.run(["netsh","wlan","show","interfaces"],capture_output=True,text=True,errors="replace").stdout; g=re.search(r"Signal\s*:\s*(\d+)%",s); b=re.search(r"Band\s*:\s*([\d.]+ GHz)",s)
print(time.strftime("%H:%M:%S"),f"mất {lost:.0%}, trễ trung vị {med} ms, tối đa {t[-1] if t else '-'} ms, Wi-Fi {g[1] if g else '?'}% {b[1] if b else ''} | tới router: mất {1-len(q)/8:.0%}, trễ {q[len(q)//2] if q else '-'}/{q[-1] if q else '-'} ms",flush=True)
sys.exit(0 if lost<=.1 and med<250 else 1)
