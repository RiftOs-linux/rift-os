# Rift OS signing certificates

Public certificates only (RSA 4096, valid 2026-12-14 to 2036-12-11). The private keys never leave Rift's build host.

| File | Certificate | Signs | SHA-256 fingerprint |
|---|---|---|---|
| `rift-boot.der` / `.pem` | Rift OS Secure Boot Signing 2026 | the Rift kernel (enrolled once as a MOK) | `69:2E:AC:9D:ED:C2:B9:FD:2B:A0:91:AD:BD:53:F2:C5:0C:12:3F:4A:05:AB:53:F9:A9:C4:E7:52:AC:92:EA:F3` |
| `rift-mok.der` / `.pem` | Rift OS Kernel Module Signing 2026 | every kernel module, NVIDIA's included (built into the kernel) | `51:93:A4:B1:EA:C9:4D:1C:82:BE:23:F4:F6:AE:7D:9B:ED:C0:3B:CF:02:14:99:63:33:75:4A:52:43:54:98:42` |

Check a file: `openssl x509 -inform DER -in rift-boot.der -noout -fingerprint -sha256`

Also published at https://dl.rift.example/keys/
