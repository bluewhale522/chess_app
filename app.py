import streamlit as st
import chess
import chess.svg
import chess.engine
import base64
import os
import shutil # Thư viện để tìm đường dẫn file hệ thống

# --- CẤU HÌNH ---
st.set_page_config(page_title="Chess Cloud Analyst", page_icon="♟️")

# --- HÀM TÌM KIẾM ENGINE THÔNG MINH ---
@st.cache_resource
def get_engine():
    """Tự động tìm Stockfish tùy theo hệ điều hành"""
    engine_path = None
    
    # 1. Kiểm tra xem có phải đang chạy trên Linux (Server) không?
    # shutil.which("stockfish") sẽ tìm file stockfish cài sẵn trong hệ thống (/usr/bin/stockfish)
    system_stockfish = shutil.which("stockfish")
    
    if system_stockfish:
        engine_path = system_stockfish # Ưu tiên dùng của hệ thống (Linux)
    elif os.path.exists("./stockfish.exe"):
        engine_path = "./stockfish.exe" # Nếu không có, tìm file exe (Windows)
    
    if engine_path is None:
        st.error("❌ Không tìm thấy Stockfish! (Kiểm tra packages.txt hoặc file .exe)")
        return None

    try:
        # Khởi chạy Engine
        engine = chess.engine.SimpleEngine.popen_uci(engine_path)
        return engine
    except Exception as e:
        st.error(f"Lỗi khởi chạy Engine: {e}")
        return None

# --- CÁC HÀM HIỂN THỊ (Giữ nguyên logic cũ) ---
def render_svg(svg):
    b64 = base64.b64encode(svg.encode('utf-8')).decode("utf-8")
    html = f'<div style="display: flex; justify-content: center;"><img src="data:image/svg+xml;base64,{b64}" width="100%"/></div>'
    st.markdown(html, unsafe_allow_html=True)

def get_eval_bar_html(score_val):
    if score_val.is_mate():
        score = 2000 if score_val.mate() > 0 else -2000
        text = f"M{abs(score_val.mate())}"
    else:
        score = score_val.score()
        text = f"{score/100:+.2f}"
    
    clamped_score = max(-1000, min(1000, score))
    white_percent = 50 + (clamped_score / 20)
    
    return f"""
    <div style="width: 100%; background-color: #444; height: 30px; border-radius: 5px; position: relative; margin-bottom: 10px; border: 1px solid #666;">
        <div style="width: {white_percent}%; background-color: #eee; height: 100%; border-radius: 5px 0 0 5px; transition: width 0.5s;"></div>
        <div style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; font-weight: bold; color: #ff3333; text-shadow: 1px 1px 0 #000;">
            {text}
        </div>
    </div>
    """

# --- GIAO DIỆN CHÍNH ---
st.title("☁️ Chess Analyst Online")

if "board" not in st.session_state:
    st.session_state.board = chess.Board()

engine = get_engine()

# --- SIDEBAR ---
with st.sidebar:
    st.header("🎮 Menu")
    if st.button("Ván mới"):
        st.session_state.board.reset()
        st.rerun()
    if st.button("Đi lại (Undo)"):
        if len(st.session_state.board.move_stack) > 0:
            st.session_state.board.pop()
            st.rerun()
    flip_board = st.checkbox("Lật bàn cờ")

# --- MAIN ---
col1, col2 = st.columns([3, 1])
with col1:
    move_input = st.text_input("Nhập nước đi (e4, Nf3...):", key="input")
with col2:
    if st.button("Đi quân"):
        try:
            st.session_state.board.push_san(move_input)
            st.rerun()
        except ValueError:
            st.toast("Nước đi sai luật!", icon="⚠️")

if engine:
    # Phân tích
    info = engine.analyse(st.session_state.board, chess.engine.Limit(time=0.5), multipv=3)
    top_score = info[0]["score"].white()
    
    st.markdown(get_eval_bar_html(top_score), unsafe_allow_html=True)
    
    arrows = []
    colors = ["#28a745cc", "#17a2b8cc", "#fd7e14cc"]
    for idx, i in enumerate(info):
        if "pv" in i:
            m = i["pv"][0]
            arrows.append(chess.svg.Arrow(m.from_square, m.to_square, color=colors[idx] if idx < 3 else "#888"))

    svg = chess.svg.board(st.session_state.board, flipped=flip_board, size=400, arrows=arrows)
    render_svg(svg)

    st.subheader("Gợi ý:")
    cols = st.columns(3)
    for idx, i in enumerate(info):
        if idx >= 3: break
        if "pv" not in i: continue
        move_san = st.session_state.board.san(i["pv"][0])
        val = i["score"].white().score()
        score = val/100 if val else "Mate"
        cols[idx].metric(f"Top {idx+1}", move_san, score)
else:
    st.warning("Đang khởi động Engine...")