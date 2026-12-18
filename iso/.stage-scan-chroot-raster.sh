#!/bin/bash
set -u
export LD_LIBRARY_PATH=/srv/resolute-dev/usr/lib/x86_64-linux-gnu/blas:/srv/resolute-dev/usr/lib/x86_64-linux-gnu/lapack:/srv/resolute-dev/usr/lib/x86_64-linux-gnu
/srv/resolute-dev/usr/bin/python3 - <<'PY'
import os, subprocess, numpy as np
from PIL import Image
CH='/var/tmp/rift-build/chroot'
pkgs = subprocess.run(['chroot', CH, 'dpkg-query', '-W', '-f=${Package}\n'], capture_output=True, text=True).stdout.split()
pkgs = sorted(p for p in pkgs if p.startswith(('rift-','qml6-module-org-rift','calamares-settings-rift','sddm-theme-rift','grub-theme-rift','plymouth-theme-rift','xdg-desktop-portal-rift')))
EXTS=('.png','.jpg','.jpeg','.webp','.gif','.ico','.bmp')
old_hits=[]; true_hits=[]; scraped=0
for pkg in pkgs:
    out = subprocess.run(['chroot', CH, 'dpkg-query', '-L', pkg], capture_output=True, text=True).stdout.splitlines()
    for p in out:
        if not (p.startswith('/usr/') or p.startswith('/etc/')): continue
        if not p.lower().endswith(EXTS): continue
        fp=CH+p
        if not os.path.isfile(fp) or os.path.islink(fp): continue
        if any(x in p for x in ('/doc/','/locale/','/man/')): continue
        try:
            im=Image.open(fp); a=np.asarray(im.convert('RGBA'))
            if a.size==0: continue
            scraped+=1
            f=a.astype(np.float32)/255.0
            r,g,b,al=f[...,0],f[...,1],f[...,2],f[...,3]
            mx=np.maximum(np.maximum(r,g),b); mn=np.minimum(np.minimum(r,g),b); d=mx-mn
            ll=(mx+mn)/2.0; denom=1.0-np.abs(2.0*ll-1.0)
            with np.errstate(divide='ignore',invalid='ignore'):
                s=np.where(denom>1e-6,d/denom,0.0)
                rd=np.where(d>1e-6,((g-b)/d)%6.0,0.0); gd=np.where(d>1e-6,((b-r)/d)+2.0,0.0); bd=np.where(d>1e-6,((r-g)/d)+4.0,0.0)
                h=np.where(mx==r,rd,np.where(mx==g,gd,bd))*60.0; h=np.mod(h,360.0)
            o=int(((s>0.12)&(h>=235.0)&(h<=325.0)&(ll>0.04)&(al>0)).sum())
            t=int(((s>0.10)&(h>=250.0)&(h<=330.0)&(d>0.04)&(ll>0.04)&(al>0)).sum())
            if o: old_hits.append((o,p))
            if t: true_hits.append((t,p))
        except Exception as e:
            pass
old_hits.sort(reverse=True); true_hits.sort(reverse=True)
print('CHROOT RASTER scanned',scraped,'files')
print('OLD-METRIC files:',len(old_hits))
for c,p in old_hits[:40]: print(' ',c,p)
print('TRUE-PURPLE files:',len(true_hits))
for c,p in true_hits[:40]: print(' ',c,p)
PY
