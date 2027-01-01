import struct
# LocationController.LoadLocation writes three sets of outdoor ratios after scene startup.
def mapscale(a):
 for end in [0x21fac68,0x21fac80,0x21fac90,0x21faca4,0x21faf20,0x21faf38,0x21faf48,0x21faf5c,0x21faf78,0x21faf90,0x21fafa0,0x21fafb4]:
  off=end-0x4000
  ins=struct.unpack_from('<I',a,off)[0]
  assert ins&0xffe00000==0x72a00000
  struct.pack_into('<I',a,off,ins-(128<<5))
 for addr,old in [(0x21facb4,64),(0x21faf6c,128),(0x21fafc4,85)]:
  off=addr-0x4000
  ins=struct.unpack_from('<I',a,off)[0]
  assert ins>>5&65535==struct.unpack('<I',struct.pack('<f',old))[0]>>16
  struct.pack_into('<I',a,off,ins+(128<<5))
