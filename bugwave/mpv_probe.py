"""Headless sound check of the libmpv inside Tubeless.app (publik report 35a07db5).
usage: python3 mpv_probe.py <libmpv.2.dylib> <media> [ao]
Plays <media> with no picture through the app's libmpv and prints what mpv reports."""
import ctypes, sys, time
lib = ctypes.CDLL(sys.argv[1])
media, ao = sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "coreaudio")
lib.mpv_create.restype = ctypes.c_void_p
lib.mpv_get_property_string.restype = ctypes.c_void_p
lib.mpv_get_property_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
lib.mpv_set_option_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
lib.mpv_initialize.argtypes = [ctypes.c_void_p]
lib.mpv_command.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_char_p)]
lib.mpv_free.argtypes = [ctypes.c_void_p]
lib.mpv_error_string.restype = ctypes.c_char_p
lib.mpv_request_log_messages.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
class Ev(ctypes.Structure):
    _fields_ = [("event_id", ctypes.c_int), ("error", ctypes.c_int), ("reply_userdata", ctypes.c_uint64), ("data", ctypes.c_void_p)]
class Log(ctypes.Structure):
    _fields_ = [("prefix", ctypes.c_char_p), ("level", ctypes.c_char_p), ("text", ctypes.c_char_p), ("log_level", ctypes.c_int)]
lib.mpv_wait_event.restype = ctypes.POINTER(Ev)
lib.mpv_wait_event.argtypes = [ctypes.c_void_p, ctypes.c_double]
h = lib.mpv_create()
def o(k, v): print(f"option {k}={v} -> {lib.mpv_set_option_string(h, k.encode(), v.encode())}")
o("vo", "null"); o("ao", ao); o("audio-device", "auto"); o("audio-client-name", "Tubeless"); o("idle", "yes"); o("ytdl", "no"); o("volume", "100")
print("initialize ->", lib.mpv_initialize(h))
lib.mpv_request_log_messages(h, b"v")
def prop(n):
    p = lib.mpv_get_property_string(h, n.encode())
    if not p: return None
    s = ctypes.cast(p, ctypes.c_char_p).value.decode(errors="replace"); lib.mpv_free(p); return s
print("mpv-version:", prop("mpv-version"), "| ffmpeg:", prop("ffmpeg-version"))
dl = prop("audio-device-list") or ""
print("audio-device-list:", dl[:400])
args = (ctypes.c_char_p * 4)(b"loadfile", media.encode(), b"replace", None)
print("loadfile ->", lib.mpv_command(h, args))
end = time.time() + 6
while time.time() < end:
    e = lib.mpv_wait_event(h, 0.2).contents
    if e.event_id == 2 and e.data:  # MPV_EVENT_LOG_MESSAGE
        m = ctypes.cast(e.data, ctypes.POINTER(Log)).contents
        t = (m.text or b"").decode(errors="replace").rstrip()
        if m.prefix in (b"ao", b"ao/coreaudio", b"ad", b"cplayer", b"ffmpeg", b"af") or m.log_level <= 30:
            print(f"  [{m.prefix.decode()}:{m.level.decode()}] {t}")
    if e.event_id == 7:  # END_FILE
        print("  END_FILE error", e.error)
for n in ["current-ao", "audio-codec-name", "audio-params", "audio-out-params", "playback-time", "duration", "ao-volume", "ao-mute", "mute", "volume", "aid", "track-list/count"]:
    print(f"{n}: {prop(n)}")
