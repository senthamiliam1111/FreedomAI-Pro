import flet as ft
import requests, json, os
from duckduckgo_search import DDGS

HISTORY_FILE = "freedom_chat_history.json"
CONFIG_FILE = "freedom_config.json"

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def search_web(query, use_tor=False):
    try:
        proxy_url = "socks5h://127.0.0.1:9050" if use_tor else None
        results = DDGS(proxy=proxy_url).text(query, max_results=4)
        if not results:
            return ""
        summary = "\n--- Live Web Research ---\n"
        for r in results:
            summary += f"- {r['title']}: {r['body']}\n"
        return summary
    except Exception:
        return ""

def read_attached_file(file_path):
    if not file_path or not os.path.exists(file_path):
        return ""
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            text = "\n".join([p.extract_text() or "" for p in reader.pages[:5]])
            return f"\n--- Attached PDF ({os.path.basename(file_path)}) ---\n{text[:3500]}\n"
        elif ext in [".png", ".jpg", ".jpeg", ".webp"]:
            return f"\n[படம் இணைக்கப்பட்டுள்ளது: {os.path.basename(file_path)}]\n"
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f"\n--- Attached File ({os.path.basename(file_path)}) ---\n{f.read()[:3500]}\n"
    except Exception as e:
        return f"\n[File Read Note: {e}]\n"

def main(page: ft.Page):
    page.title = "Freedom AI Pro"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0

    cfg = load_json(CONFIG_FILE, {
        "host": "127.0.0.1",
        "port": "11434",
        "groq_key": "",
        "selected_mode": "⚡ Fast Cloud: Llama-3.3-70B"
    })
    chat_history = load_json(HISTORY_FILE, [])
    attached_file_path = {"path": None}

    host_ip = ft.TextField(label="Offline/PC IP", value=cfg.get("host", "127.0.0.1"), expand=True, text_size=12, dense=True)
    port_num = ft.TextField(label="Port", value=cfg.get("port", "11434"), width=85, text_size=12, dense=True)
    groq_api_key = ft.TextField(
        label="Groq API Key (Pre-loaded)",
        value=cfg.get("groq_key", ""),
        password=True,
        can_reveal_password=True,
        text_size=12,
        dense=True
    )
    web_search_toggle = ft.Switch(label="🌐 Web Research", value=False)
    tor_proxy_toggle = ft.Switch(label="🛡️ Tor IP Hide", value=False)
    status_badge = ft.Text("🟢 Ready", size=11, color="green")
    attachment_badge = ft.Text("", size=11, color="amber")

    def save_settings(e=None):
        cfg["host"] = host_ip.value.strip()
        cfg["port"] = port_num.value.strip()
        cfg["groq_key"] = groq_api_key.value.strip()
        cfg["selected_mode"] = model_dropdown.value
        save_json(CONFIG_FILE, cfg)
        status_badge.value = "✅ Saved"
        page.update()

    model_dropdown = ft.Dropdown(
        value=cfg.get("selected_mode", "⚡ Fast Cloud: Llama-3.3-70B"),
        text_size=11,
        dense=True,
        content_padding=ft.padding.symmetric(horizontal=8, vertical=4),
        options=[
            ft.dropdown.Option("⚡ Fast Cloud: Llama-3.3-70B"),
            ft.dropdown.Option("🧠 Fast Cloud: DeepSeek-R1"),
            ft.dropdown.Option("📱 Offline Phone: gemma2:2b"),
            ft.dropdown.Option("💻 PC Server: qwen2.5-coder:7b")
        ],
        on_change=save_settings
    )

    def on_file_picked(e: ft.FilePickerResultEvent):
        if e.files:
            attached_file_path["path"] = e.files[0].path
            attachment_badge.value = f"📎 {e.files[0].name}"
        elif e.path:
            attached_file_path["path"] = e.path
            attachment_badge.value = f"📁 {os.path.basename(e.path)}"
        else:
            attached_file_path["path"] = None
            attachment_badge.value = ""
        page.update()

    file_picker = ft.FilePicker(on_result=on_file_picked)
    page.overlay.append(file_picker)

    chat_box = ft.ListView(expand=True, spacing=6, auto_scroll=True, padding=8)

    def render_saved_history():
        chat_box.controls.clear()
        for item in chat_history[-40:]:
            role_color = "cyan" if item["role"] == "user" else "white"
            prefix = "நீ" if item["role"] == "user" else "AI"
            chat_box.controls.append(ft.Text(f"{prefix}: {item['content']}", color=role_color, size=13, selectable=True))
        page.update()

    render_saved_history()

    def clear_history(e):
        chat_history.clear()
        save_json(HISTORY_FILE, chat_history)
        chat_box.controls.clear()
        page.update()

    user_input = ft.TextField(
        hint_text="தமிழில் கேளுங்கள்...",
        expand=True,
        multiline=True,
        min_lines=1,
        max_lines=3,
        text_size=13,
        dense=True
    )

    def send_message(e):
        prompt = user_input.value.strip()
        if not prompt and not attached_file_path["path"]:
            return

        file_context = read_attached_file(attached_file_path["path"])
        display_prompt = prompt + (f" [{attachment_badge.value}]" if attachment_badge.value else "")

        chat_box.controls.append(ft.Text(f"நீ: {display_prompt}", color="cyan", weight="bold", size=13))
        chat_history.append({"role": "user", "content": display_prompt})

        user_input.value = ""
        attached_file_path["path"] = None
        attachment_badge.value = ""

        ai_text = ft.Text("AI: ⚡ ...", color="white", size=13, selectable=True)
        chat_box.controls.append(ai_text)
        page.update()

        web_context = search_web(prompt, use_tor=tor_proxy_toggle.value) if web_search_toggle.value else ""
        sys_msg = (
            "நீ என்னுடைய முழு சுதந்திரம் கொண்ட All-in-All AI Coworker (Developer, Researcher, Security Analyst). "
            "பயனர் Tanglish-ல் கேட்டாலும் எப்போதும் சுத்தமான தமிழ் எழுத்துக்களில் நேரடியாகவும் தெளிவாகவும் பதில் சொல்.\n"
            + file_context + web_context
        )

        mode = model_dropdown.value
        key = groq_api_key.value.strip()

        try:
            if "Fast Cloud" in mode:
                cloud_model = "llama-3.3-70b-versatile" if "Llama" in mode else "deepseek-r1-distill-llama-70b"
                res = requests.post(
                    "https://groq.com",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": cloud_model,
                        "messages": [
                            {"role": "system", "content": sys_msg},
                            {"role": "user", "content": prompt or "இந்த ஃபைலை ஆய்வு செய்து தமிழில் விளக்கு."}
                        ]
                    },
                    timeout=30
                )
                data = res.json()
                if "choices" in data:
                    full_reply = data["choices"][0]["message"]["content"]
                else:
                    full_reply = f"API Note: {data}"
                ai_text.value = f"AI: {full_reply}"
                page.update()
            else:
                local_model = "qwen2.5-coder:7b" if "PC Server" in mode else "gemma2:2b"
                full_url = f"http://{host_ip.value.strip()}:{port_num.value.strip()}/api/chat"
                res = requests.post(full_url, json={
                    "model": local_model,
                    "messages": [
                        {"role": "system", "content": sys_msg},
                        {"role": "user", "content": prompt or "இந்த ஃபைலை ஆய்வு செய்து தமிழில் விளக்கு."}
                    ],
                    "stream": True,
                    "options": {"num_thread": 8, "num_ctx": 2048}
                }, stream=True, timeout=180)

                full_reply = ""
                for line in res.iter_lines():
                    if line:
                        chunk = json.loads(line.decode("utf-8"))
                        token = chunk.get("message", {}).get("content", "")
                        full_reply += token
                        ai_text.value = f"AI: {full_reply}"
                        page.update()

            chat_history.append({"role": "assistant", "content": full_reply})
            save_json(HISTORY_FILE, chat_history)
        except Exception as err:
            ai_text.value = f"இணைப்புப் பிழை: {err}"
            page.update()

    header_bar = ft.Container(
        padding=ft.padding.symmetric(horizontal=8, vertical=2),
        bgcolor="#161b22",
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(spacing=6, controls=[
                    ft.Text("⚡ Freedom AI", size=15, weight="bold", color="green"),
                    status_badge
                ]),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Clear History", icon_size=17, on_click=clear_history)
            ]
        )
    )

    settings_tile = ft.ExpansionTile(
        title=ft.Text("⚙️ API Key, Offline IP/Port & VPN Settings", size=11),
        controls_padding=6,
        controls=[
            groq_api_key,
            ft.Row([host_ip, port_num, ft.ElevatedButton("Save", on_click=save_settings)]),
            ft.Row([web_search_toggle, tor_proxy_toggle], wrap=True)
        ]
    )

    bottom_bar = ft.Container(

        padding=ft.padding.symmetric(horizontal=4, vertical=4),
        bgcolor="#161b22",
        content=ft.Column(
            spacing=3,
            controls=[
                ft.Row(
                    spacing=2,
                    controls=[
                        ft.IconButton(ft.Icons.ATTACH_FILE, tooltip="Document", icon_size=18, on_click=lambda _: file_picker.pick_files()),
                        ft.IconButton(ft.Icons.FOLDER_OPEN, tooltip="Folder", icon_size=18, on_click=lambda _: file_picker.get_directory_path()),
                        ft.IconButton(ft.Icons.CAMERA_ALT, tooltip="Camera/Image", icon_size=18, on_click=lambda _: file_picker.pick_files(file_type=ft.FilePickerFileType.IMAGE)),
                        ft.IconButton(ft.Icons.MIC, tooltip="Voice", icon_size=18, on_click=lambda _: user_input.focus()),
                        ft.Container(expand=True, content=model_dropdown)
                    ]
                ),
                ft.Row(
                    spacing=4,
                    controls=[
                        user_input,
                        ft.IconButton(ft.Icons.SEND, icon_color="green", icon_size=22, on_click=send_message)
                    ]
                )
            ]
        )
    )

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                expand=True,
                spacing=2,
                controls=[
                    header_bar,
                    settings_tile,
                    chat_box,
                    ft.Container(padding=ft.padding.symmetric(horizontal=8), content=attachment_badge),
                    bottom_bar
                ]
            )
        )
    )

ft.app(target=main)
