# Live logger used on the RPi4 ("sauna") 2026-11-24. READ-ONLY: opens the UARTs O_RDONLY, never writes to the bus.
# Logs each changed, checksum-valid 6-byte frame to /tmp/live-{g,w}.log. g = green line (ttyAMA0), w = white line (ttyAMA3).
import os,time,threading
def run(dev,tag):
    os.system(f"stty -F {dev} 9600 raw -echo cs8 -cstopb -parenb")
    fd=os.open(dev,os.O_RDONLY);buf=b"";last=None
    with open(f"/tmp/live-{tag}.log","a") as f:
        while True:
            buf+=os.read(fd,64)
            while len(buf)>=6:
                fr=buf[:6]
                if sum(fr[:5])&0xFF!=fr[5]: buf=buf[1:];continue
                buf=buf[6:]
                if fr!=last:
                    f.write(time.strftime("%H:%M:%S ")+fr.hex(" ")+"\n");f.flush();last=fr
for d,t in (("/dev/ttyAMA0","g"),("/dev/ttyAMA3","w")): threading.Thread(target=run,args=(d,t),daemon=True).start()
while True: time.sleep(1)
