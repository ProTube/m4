import os
import json
import urllib.parse
import urllib.request

# Xtream config (5gtv.online)
XTREAM_BASE = "http://5gtv.online:80"
USERNAME = "164882"
PASSWORD = "828282"
EXTENSION = "ts"  # "m3u8" ya "ts"
BANDWIDTH = "5550000"

# Apne GitHub repo ka raw URL
GITHUB_RAW_BASE = "https://raw.githubusercontent.com/ProTube/m4/refs/heads/main/streams"

OUT_DIR = "streams"
MASTER_M3U = "playlist.m3u"
UA = "IPTVSmartersPro"

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))

def main():
    base = XTREAM_BASE.strip().rstrip("/")
    enc_user = urllib.parse.quote(USERNAME.strip())
    enc_pass = urllib.parse.quote(PASSWORD.strip())
    api = f"{base}/player_api.php?username={enc_user}&password={enc_pass}"

    # 1. Categories fetch
    cat_map = {}
    try:
        cats = fetch_json(f"{api}&action=get_live_categories")
        if isinstance(cats, list):
            for c in cats:
                cat_map[str(c.get("category_id", ""))] = c.get("category_name", "Live Channels")
    except Exception:
        pass

    # 2. Live streams fetch
    streams = fetch_json(f"{api}&action=get_live_streams")
    if not isinstance(streams, list) or not streams:
        raise RuntimeError("Xtream server se koi live channel nahi mila")

    os.makedirs(OUT_DIR, exist_ok=True)
    m3u_lines = ["#EXTM3U"]
    count = 0

    for ch in streams:
        stream_id = str(ch.get("stream_id", "")).strip()
        if not stream_id:
            continue

        name = (ch.get("name") or f"Channel {count + 1}").replace("\n", " ").strip()
        cat_id = str(ch.get("category_id", ""))
        group = (ch.get("category_name") or cat_map.get(cat_id, "Live Channels")).replace('"', "'")
        logo = (ch.get("stream_icon") or "").replace('"', "")
        epg_id = str(ch.get("epg_channel_id") or stream_id)

        # Direct Xtream stream URL
        stream_url = f"{base}/live/{enc_user}/{enc_pass}/{stream_id}.{EXTENSION}"

        # Agar EXTENSION "m3u8" ho to HLS wrapper banega, warna "ts" ke liye clean .m3u wrapper
        if EXTENSION.lower() == "m3u8":
            wrapper_ext = "m3u8"
            wrapper_content = (
                "#EXTM3U\n"
                "#EXT-X-VERSION:3\n"
                f"#EXT-X-STREAM-INF:PROGRAM-ID=1,BANDWIDTH={BANDWIDTH}\n"
                f"{stream_url}\n"
            )
            playlist_link = f"{GITHUB_RAW_BASE.rstrip('/')}/{stream_id}.{wrapper_ext}"
        else:
            wrapper_ext = "m3u"
            wrapper_content = f"#EXTM3U\n{stream_url}\n"
            # .ts ke liye playlist.m3u mein direct stream URL sabse reliable hota hai
            playlist_link = stream_url

        with open(os.path.join(OUT_DIR, f"{stream_id}.{wrapper_ext}"), "w", encoding="utf-8") as f:
            f.write(wrapper_content)

        m3u_lines.append(
            f'#EXTINF:-1 tvg-id="{epg_id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{group}",{name}'
        )
        m3u_lines.append(playlist_link)
        count += 1

    with open(MASTER_M3U, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")

    print(f"Done! {count} Xtream channels aur wrapper files generate ho gayi.")

if __name__ == "__main__":
    main()
