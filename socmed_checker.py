#!/usr/bin/env python3
"""
Social Media Account Checker
Cek keaktifan akun Instagram, Facebook, dan X (Twitter) tanpa API key.
Menggunakan: requests, BeautifulSoup, instaloader
"""

import sys
import time
import requests
from datetime import datetime
from bs4 import BeautifulSoup

# ── Coba import instaloader (opsional) ──────────────────────────────────────
try:
    import instaloader
    HAS_INSTALOADER = True
except ImportError:
    HAS_INSTALOADER = False

# ── Konstanta ────────────────────────────────────────────────────────────────
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# ── Warna terminal ───────────────────────────────────────────────────────────
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    GREEN  = "\033[92m"
    RED    = "\033[91m"
    YELLOW = "\033[93m"
    CYAN   = "\033[96m"
    PINK   = "\033[95m"
    BLUE   = "\033[94m"

def header():
    print(f"""
{C.CYAN}{C.BOLD}╔══════════════════════════════════════════╗
║     Social Media Account Checker  v1.0   ║
║   Instagram · Facebook · X (Twitter)     ║
╚══════════════════════════════════════════╝{C.RESET}
""")

def divider(label="", color=C.CYAN):
    if label:
        print(f"\n{color}{C.BOLD}── {label} {'─' * (38 - len(label))}{C.RESET}")
    else:
        print(f"{color}{'─' * 44}{C.RESET}")

def status_icon(ok: bool) -> str:
    return f"{C.GREEN}✔{C.RESET}" if ok else f"{C.RED}✘{C.RESET}"

def info(key: str, value: str, indent: int = 2):
    pad = " " * indent
    print(f"{pad}{C.YELLOW}{key:<22}{C.RESET}: {value}")

# ═══════════════════════════════════════════════════════════════════════════
# INSTAGRAM
# ═══════════════════════════════════════════════════════════════════════════
def check_instagram(username: str) -> dict:
    result = {
        "platform": "Instagram",
        "username": username,
        "exists": False,
        "is_private": None,
        "is_verified": None,
        "full_name": None,
        "bio": None,
        "followers": None,
        "following": None,
        "post_count": None,
        "last_post": None,
        "profile_url": f"https://www.instagram.com/{username}/",
        "error": None,
    }

    if not HAS_INSTALOADER:
        result["error"] = "instaloader tidak terinstall. Jalankan: pip install instaloader"
        return result

    try:
        L = instaloader.Instaloader()
        profile = instaloader.Profile.from_username(L.context, username)

        result["exists"]      = True
        result["is_private"]  = profile.is_private
        result["is_verified"] = profile.is_verified
        result["full_name"]   = profile.full_name or "-"
        result["bio"]         = (profile.biography or "").replace("\n", " ") or "-"
        result["followers"]   = f"{profile.followers:,}"
        result["following"]   = f"{profile.followees:,}"
        result["post_count"]  = f"{profile.mediacount:,}"

        # Ambil tanggal post terakhir (hanya untuk akun publik)
        if not profile.is_private and profile.mediacount > 0:
            try:
                post = next(profile.get_posts())
                result["last_post"] = post.date_utc.strftime("%d %b %Y %H:%M UTC")
            except StopIteration:
                result["last_post"] = "Tidak ada post"
        elif profile.is_private:
            result["last_post"] = "Akun privat – tidak bisa diakses"

    except instaloader.exceptions.ProfileNotExistsException:
        result["exists"] = False
    except instaloader.exceptions.ConnectionException as e:
        result["error"] = f"Koneksi gagal: {e}"
    except Exception as e:
        result["error"] = str(e)

    return result


# ═══════════════════════════════════════════════════════════════════════════
# FACEBOOK  (hanya profil/page publik via scraping)
# ═══════════════════════════════════════════════════════════════════════════
def check_facebook(username: str) -> dict:
    result = {
        "platform": "Facebook",
        "username": username,
        "exists": False,
        "full_name": None,
        "category": None,
        "followers": None,
        "profile_url": f"https://www.facebook.com/{username}",
        "note": None,
        "error": None,
    }

    url = f"https://www.facebook.com/{username}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)

        if resp.status_code == 404:
            result["exists"] = False
            return result

        # Facebook sering redirect ke login, tapi tetap memberi 200
        if "login" in resp.url.lower() and username not in resp.url.lower():
            result["exists"] = True  # URL berubah ke login → akun mungkin ada
            result["note"] = "Facebook memblokir scraping; cek manual di browser"
            return result

        soup = BeautifulSoup(resp.text, "html.parser")

        # Cek apakah akun ditemukan
        not_found_signals = [
            "page not found", "this content isn't available",
            "halaman tidak tersedia", "konten ini tidak tersedia"
        ]
        page_text = resp.text.lower()
        if any(s in page_text for s in not_found_signals):
            result["exists"] = False
            return result

        result["exists"] = True

        # Ambil title sebagai nama
        title_tag = soup.find("title")
        if title_tag:
            raw = title_tag.text.strip()
            # Hilangkan " | Facebook" atau " - Facebook"
            for sep in [" | Facebook", " - Facebook", "| Facebook", "- Facebook"]:
                raw = raw.replace(sep, "")
            result["full_name"] = raw.strip() or "-"

        # Meta description (kadang mengandung info followers/likes)
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc and meta_desc.get("content"):
            desc = meta_desc["content"]
            result["followers"] = desc[:120]   # potong agar tidak terlalu panjang

        result["note"] = (
            "Facebook membatasi scraping; data mungkin tidak lengkap. "
            "Gunakan Graph API untuk hasil akurat."
        )

    except requests.exceptions.ConnectionError:
        result["error"] = "Tidak bisa terhubung ke Facebook"
    except Exception as e:
        result["error"] = str(e)

    return result


# ═══════════════════════════════════════════════════════════════════════════
# X / TWITTER  (via Nitter publik – tanpa API key)
# ═══════════════════════════════════════════════════════════════════════════
NITTER_INSTANCES = [
    "https://nitter.privacydev.net",
    "https://nitter.poast.org",
    "https://nitter.nl",
]

def check_x(username: str) -> dict:
    result = {
        "platform": "X (Twitter)",
        "username": username,
        "exists": False,
        "display_name": None,
        "bio": None,
        "followers": None,
        "following": None,
        "tweets": None,
        "joined": None,
        "last_tweet": None,
        "profile_url": f"https://x.com/{username}",
        "source": None,
        "error": None,
    }

    for instance in NITTER_INSTANCES:
        url = f"{instance}/{username}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)

            if resp.status_code == 404:
                result["exists"] = False
                result["source"] = instance
                return result

            if resp.status_code != 200:
                continue  # coba instance berikutnya

            soup = BeautifulSoup(resp.text, "html.parser")

            # Deteksi "user not found"
            error_panel = soup.find(class_="error-panel")
            if error_panel and "not found" in error_panel.text.lower():
                result["exists"] = False
                result["source"] = instance
                return result

            result["exists"] = True
            result["source"] = instance

            # Nama tampil
            name_tag = soup.find(class_="profile-card-fullname")
            if name_tag:
                result["display_name"] = name_tag.text.strip()

            # Bio
            bio_tag = soup.find(class_="profile-bio")
            if bio_tag:
                result["bio"] = bio_tag.get_text(" ", strip=True)[:200] or "-"

            # Stats: followers, following, tweets
            stats = soup.find_all(class_="profile-stat-num")
            stat_labels = soup.find_all(class_="profile-stat-header")
            stat_map = {}
            for num, lbl in zip(stats, stat_labels):
                stat_map[lbl.text.strip().lower()] = num.text.strip()

            result["tweets"]    = stat_map.get("tweets", "-")
            result["following"] = stat_map.get("following", "-")
            result["followers"] = stat_map.get("followers", "-")

            # Tanggal bergabung
            joined_tag = soup.find(class_="profile-joindate")
            if joined_tag:
                result["joined"] = joined_tag.get_text(strip=True).replace("Joined", "").strip()

            # Tweet terakhir
            timeline_items = soup.find_all(class_="tweet-date")
            if timeline_items:
                result["last_tweet"] = timeline_items[0].find("a")["title"] if timeline_items[0].find("a") else "-"

            return result  # berhasil, tidak perlu coba instance lain

        except requests.exceptions.ConnectionError:
            continue  # coba instance berikutnya
        except Exception as e:
            result["error"] = str(e)
            continue

    if not result["exists"] and not result["error"]:
        result["error"] = "Semua Nitter instance tidak bisa diakses saat ini"

    return result


# ═══════════════════════════════════════════════════════════════════════════
# PRINT RESULT
# ═══════════════════════════════════════════════════════════════════════════
def print_instagram(r: dict):
    divider("INSTAGRAM", C.PINK)
    print(f"  {status_icon(r['exists'])}  @{r['username']}  →  {r['profile_url']}")

    if r["error"]:
        print(f"  {C.RED}Error: {r['error']}{C.RESET}")
        return

    if not r["exists"]:
        print(f"  {C.RED}Akun tidak ditemukan.{C.RESET}")
        return

    info("Nama Lengkap",  r["full_name"] or "-")
    info("Bio",           (r["bio"] or "-")[:80])
    info("Followers",     r["followers"] or "-")
    info("Following",     r["following"] or "-")
    info("Jumlah Post",   r["post_count"] or "-")
    info("Post Terakhir", r["last_post"] or "-")
    info("Privat",        "Ya" if r["is_private"] else "Tidak")
    info("Verified",      "Ya" if r["is_verified"] else "Tidak")


def print_facebook(r: dict):
    divider("FACEBOOK", C.BLUE)
    print(f"  {status_icon(r['exists'])}  {r['username']}  →  {r['profile_url']}")

    if r["error"]:
        print(f"  {C.RED}Error: {r['error']}{C.RESET}")
        return

    if not r["exists"]:
        print(f"  {C.RED}Akun/Page tidak ditemukan.{C.RESET}")
        return

    info("Nama",        r["full_name"] or "-")
    info("Deskripsi",   (r["followers"] or "-")[:100])
    if r["note"]:
        print(f"\n  {C.YELLOW}ℹ  {r['note']}{C.RESET}")


def print_x(r: dict):
    divider("X (Twitter)", C.CYAN)
    print(f"  {status_icon(r['exists'])}  @{r['username']}  →  {r['profile_url']}")

    if r["error"]:
        print(f"  {C.RED}Error: {r['error']}{C.RESET}")
        return

    if not r["exists"]:
        print(f"  {C.RED}Akun tidak ditemukan.{C.RESET}")
        return

    info("Nama Tampil",    r["display_name"] or "-")
    info("Bio",            (r["bio"] or "-")[:80])
    info("Followers",      r["followers"] or "-")
    info("Following",      r["following"] or "-")
    info("Total Tweet",    r["tweets"] or "-")
    info("Bergabung",      r["joined"] or "-")
    info("Tweet Terakhir", r["last_tweet"] or "-")
    info("Sumber Data",    r["source"] or "-")


# ═══════════════════════════════════════════════════════════════════════════
# MENU
# ═══════════════════════════════════════════════════════════════════════════
def show_menu():
    print(f"{C.BOLD}Pilih platform yang ingin dicek:{C.RESET}\n")
    print(f"  {C.PINK}[1]{C.RESET}  Instagram")
    print(f"  {C.BLUE}[2]{C.RESET}  Facebook")
    print(f"  {C.CYAN}[3]{C.RESET}  X (Twitter)")
    print(f"  {C.YELLOW}[0]{C.RESET}  Keluar\n")


def get_choice() -> str:
    valid = {"1", "2", "3", "0"}
    while True:
        pilihan = input(f"{C.BOLD}Pilihan (1/2/3/0): {C.RESET}").strip()
        if pilihan in valid:
            return pilihan
        print(f"  {C.RED}Input tidak valid. Masukkan angka 1, 2, 3, atau 0.{C.RESET}")


# ═══════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════
def main():
    header()

    while True:
        show_menu()
        pilihan = get_choice()

        if pilihan == "0":
            print(f"\n{C.GREEN}Terima kasih! Sampai jumpa.{C.RESET}\n")
            break

        elif pilihan == "1":
            username = input(f"\n{C.PINK}Instagram username{C.RESET} (tanpa @): ").strip()
            if username:
                print(f"\n{C.YELLOW}Mengambil data Instagram...{C.RESET}")
                r = check_instagram(username)
                print_instagram(r)
            else:
                print(f"  {C.RED}Username tidak boleh kosong.{C.RESET}")

        elif pilihan == "2":
            username = input(f"\n{C.BLUE}Facebook username/page{C.RESET}: ").strip()
            if username:
                print(f"\n{C.YELLOW}Mengambil data Facebook...{C.RESET}")
                r = check_facebook(username)
                print_facebook(r)
            else:
                print(f"  {C.RED}Username tidak boleh kosong.{C.RESET}")

        elif pilihan == "3":
            username = input(f"\n{C.CYAN}X/Twitter username{C.RESET} (tanpa @): ").strip()
            if username:
                print(f"\n{C.YELLOW}Mengambil data X/Twitter...{C.RESET}")
                r = check_x(username)
                print_x(r)
            else:
                print(f"  {C.RED}Username tidak boleh kosong.{C.RESET}")

        divider()
        print(f"\n{C.GREEN}Selesai! {datetime.now().strftime('%d %b %Y %H:%M:%S')}{C.RESET}\n")

        # Tanya apakah ingin cek lagi
        lagi = input(f"Cek akun lain? {C.BOLD}(y/n){C.RESET}: ").strip().lower()
        if lagi != "y":
            print(f"\n{C.GREEN}Terima kasih! Sampai jumpa.{C.RESET}\n")
            break
        print()


if __name__ == "__main__":
    main()
