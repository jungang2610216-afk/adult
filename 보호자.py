import streamlit as st
import os
import base64
import plotly.graph_objects as go
import numpy as np

# 🎨 1. 보호자용 디자인 시스템 + 뿅! 나타나는 애니메이션 CSS 추가
st.set_page_config(page_title="주변 환경 분석 기반 AI 밤길 안심 길찾기 - 보호자용", layout="centered")
st.markdown("""
<style>
.stApp {
max-width: 430px;
margin: 0 auto;
border: 4px solid #2F5A96;
padding: 15px;
border-radius: 40px;
background-color: #FFFFFF;
font-family: 'Malgun Gothic', sans-serif;
}
.main-header {
background-color: #77A8ED;
color: white;
padding: 10px;
border-radius: 12px;
text-align: center;
font-weight: bold;
margin-bottom: 10px;
}
@keyframes bounceIn {
0% { opacity: 0; transform: scale(0.9) translateY(-10px); }
50% { transform: scale(1.03) translateY(2px); }
100% { opacity: 1; transform: scale(1) translateY(0); }
}
.ai-guide-box {
background-color: #F4FAF7;
padding: 12px;
border-radius: 10px;
font-size: 12px;
line-height: 1.6;
border-left: 4px solid #7ECCA9;
margin: 8px 0;
color: #2F5A96;
font-weight: bold;
white-space: pre-wrap;
animation: bounceIn 0.4s ease-out forwards;
}
.alert-active {
border-left: 4px solid #E53E3E !important;
background-color: #FFF5F5 !important;
color: #E53E3E !important;
}
.route-title { font-size: 15px; font-weight: bold; color: #2F5A96; }
.route-meta { font-size: 13px; color: #64748B; margin-bottom: 5px; }
.widget-container { display: flex; justify-content: space-between; gap: 8px; margin-top: 8px; }
.widget-box {
flex: 1;
border: 1px solid #77A8ED;
border-radius: 12px;
padding: 10px;
text-align: center;
background-color: #F7EFB7;
}
.widget-lbl { font-size: 11px; color: #2F5A96; font-weight: bold; margin-bottom: 2px; }
.widget-val { font-size: 14px; font-weight: bold; color: #2F5A96; }
.stButton>button { border-radius: 12px !important; }

.score-badge-box {
    background-color: #EEF4FC;
    padding: 10px 14px;
    border-radius: 12px;
    font-size: 12px;
    color: #2F5A96;
    border: 1px solid #77A8ED;
    margin: 8px 0;
}
</style>
""", unsafe_allow_html=True)
     
# 🔄 2. 세션 상태 정의
if "map_view" not in st.session_state: st.session_state.map_view = "my_map"
if "demo_scenario" not in st.session_state: st.session_state.demo_scenario = "1️⃣ 자녀가 우리집에 있음"
if "sim_step" not in st.session_state: st.session_state.sim_step = 0 
if "selected_route_id" not in st.session_state: st.session_state.selected_route_id = "route_3"

# 📍 안심 장소 설정 데이터 및 출발지
geofence_place = "우리집"
geofence_coords = [47.2, 86.5]
start_coords = [78.5, 12.0]

# 🗺️ 이미지 3장 경로 노드 데이터 세트
CHILD_ROUTES_DATA = {
    "route_1": {
        "name": "🥈 균형 안심 경로",
        "nodes": [start_coords, [65.0, 22.0], [53.5, 38.0], [35.2, 58.5], [26.0, 61.0], [42.0, 78.5], geofence_coords],
        "score": "평균 안전도: 82.4점",
        "detail": "⏱️ 10분 걸음 | 🏃 1,200 걸음\n지도에 표시된 57개의 가로등과 10개의 CCTV 밀도를 고르게 반영하여 안전성과 소요 시간이 절충되었습니다."
    },
    "route_2": {
        "name": "🥉 최단 일반 경로",
        "nodes": [start_coords, [55.0, 36.0], [45.5, 52.0], [50.0, 68.0], [58.2, 79.5], geofence_coords],
        "score": "평균 안전도: 73.1점",
        "detail": "⏱️ 16분 걸음 | 🏃 1,800 걸음\n선 길이 1260m 기준의 코스입니다. 안전 가로등 인프라 밀도는 다른 선택지에 비해 낮지만 최적 동선을 지원합니다."
    },
    "route_3": {
        "name": "🥇 최적 안심 경로",
        "nodes": [start_coords, [68.0, 42.0], [52.0, 60.5], [40.0, 73.0], geofence_coords],
        "score": "평균 안전도: 91.2점 (강력 추천)",
        "detail": "⏱️ 6분 걸음 | 🏃 743 걸음\n지도 상 가장 직관적인 520m 전방 최적 선 길이를 가집니다. 24시 편의점 대피 거점 및 큰길 위주라 밤길 가시성이 뛰어납니다."
    }
}

active_route = CHILD_ROUTES_DATA[st.session_state.selected_route_id]
max_route_idx = len(active_route["nodes"]) - 1

# 🎬 시나리오 제어 연산 규칙
if st.session_state.demo_scenario == "1️⃣ 자녀가 우리집에 있음":
    child_sharing = True
    child_pos = geofence_coords
    alert_text = f"🤖 [실시간 안심 알림]\n자녀가 지정된 안심 장소인 [{geofence_place}] 지역 내에 안전하게 머무르고 있습니다."
    alert_style = "ai-guide-box"
elif st.session_state.demo_scenario == "2️⃣ 자녀가 집에서 멀어짐":
    child_sharing = True
    child_pos = active_route["nodes"][st.session_state.sim_step]
    
    if st.session_state.sim_step == max_route_idx:
        alert_text = f"🏠 [귀가 완료 알림]\n자녀가 선택한 [{active_route['name']}]를 통해 [{geofence_place}]에 안심 귀가 완료했습니다!"
        alert_style = "ai-guide-box"
    else:
        alert_text = f"🚨 [실시간 이동 관제]\n주의! 자녀가 [{active_route['name']}]를 선택하여 이동 중입니다. (현재 {st.session_state.sim_step}/{max_route_idx} 구간 통과)"
        alert_style = "ai-guide-box alert-active"
else:
    child_sharing = False
    child_pos = None
    alert_text = "⚠️ [관제 중단 안내]\n자녀가 본인 기기에서 '위치 공유' 권한을 비허용으로 변경하여 위치 추적이 일시 차단되었습니다."
    alert_style = "ai-guide-box alert-active"
     
# =========================================================================
# 🗺️ 대화형 지도 렌더링 함수
# =========================================================================
def render_parent_map():
    fig = go.Figure()
    current_bg = "지도.png"
         
    if os.path.exists(current_bg):
        with open(current_bg, "rb") as f:
            encoded_image = base64.b64encode(f.read()).decode()
        fig.add_layout_image(
            dict(
                source=f"data:image/png;base64,{encoded_image}",
                xref="x", yref="y", x=0, y=100, sizex=100, sizey=100,
                sizing="stretch", opacity=1.0, layer="below"
            )
        )
    else:
        fig.add_annotation(text="📂 폴더 내에 '지도.png' 이미지 맵 파일이 필요합니다.", x=50, y=50, showarrow=False)
         
    # 🟢 1. [내 지도 보기] 모드
    if st.session_state.map_view == "my_map":
        fig.add_trace(go.Scatter(
            x=[geofence_coords[0]], y=[geofence_coords[1]], mode="markers",
            marker=dict(size=24, color="rgba(119, 168, 237, 0.4)", line=dict(color="rgba(119, 168, 237, 1.0)", width=2)),
            showlegend=False, hoverinfo="skip"
        ))
        fig.add_trace(go.Scatter(
            x=[geofence_coords[0]], y=[geofence_coords[1]], mode="markers",
            marker=dict(size=10, color="rgba(119, 168, 237, 1.0)"),
            showlegend=False, hoverinfo="skip"
        ))
         
    # 🧒 2. [자녀 위치 관제] 모드
    if st.session_state.map_view == "child_map":
        # 🏠 안심 장소 마커 (여기 폰트 설정도 family로 완벽 수정)
        fig.add_trace(go.Scatter(
            x=[geofence_coords[0]], y=[geofence_coords[1]], mode="markers+text",
            marker=dict(size=14, color="#2F5A96", symbol="hexagram"),
            text=f"🏠 {geofence_place}", textposition="top center",
            textfont=dict(size=11, color="#2F5A96", family="Malgun Gothic"), showlegend=False, hoverinfo="skip"
        ))
        
        if st.session_state.demo_scenario == "2️⃣ 자녀가 집에서 멀어짐" and child_sharing:
            rx = [p[0] for p in active_route["nodes"]]
            ry = [p[1] for p in active_route["nodes"]]
            fig.add_trace(go.Scatter(
                x=rx, y=ry, mode="lines+markers",
                line=dict(color="#2F5A96", width=4, dash="solid"),
                marker=dict(size=6, color="#77A8ED"),
                showlegend=False, hoverinfo="skip"
            ))
         
        if child_sharing and child_pos is not None:
            # 🧒 자녀 현재위치 마커 (오류가 났던 fontname 속성을 family로 완벽하게 수정!)
            fig.add_trace(go.Scatter(
                x=[child_pos[0]], y=[child_pos[1]], mode="markers+text",
                marker=dict(size=13, color="#F59E0B", line=dict(color="#000000", width=1)),
                text="🧒 자녀 현재위치", textposition="bottom center",
                textfont=dict(size=11, color="#000000", family="Malgun Gothic"), showlegend=False, hoverinfo="skip"
            ))
        else:
            fig.add_annotation(
                text="⚠️ 자녀가 위치 공유를 비허용했습니다.",
                xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
                font=dict(size=13, color="#E53E3E"), bgcolor="white", bordercolor="#E53E3E", borderpad=8
            )
         
    fig.update_xaxes(visible=False, range=[0, 100], fixedrange=True)
    fig.update_yaxes(visible=False, range=[0, 100], scaleanchor="x", scaleratio=1, fixedrange=True)
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0), height=380,
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", dragmode=False
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
     
# ==========================================
# 📱 보호자 메인 UI 레이아웃
# ==========================================
st.markdown('<div class="main-header">✨ 주변 환경 분석 기반 AI 밤길 안심 길찾기 (보호자용)</div>', unsafe_allow_html=True)
st.info("이 서비스는 범죄를 예측하지 않습니다. 길의 환경 요소(조명, 자연적 감시, 활동성 등)를 바탕으로 야간 보행자가 얼마나 안심하고 걸을 수 있는지를 AI가 평가합니다. (CPTED 기반)", icon="ℹ️")
     
col_p, col_s, col_m = st.columns([1, 4, 1])
with col_p: st.button("👤", key="p_prof")
with col_s:
    selected_scenario = st.selectbox(
        "",
        ["1️⃣ 자녀가 우리집에 있음", "2️⃣ 자녀가 집에서 멀어짐", "3️⃣ 자녀가 위치 공유를 끔"],
        label_visibility="collapsed", key="parent_demo_select"
    )
    if selected_scenario != st.session_state.demo_scenario:
        st.session_state.demo_scenario = selected_scenario
        st.session_state.sim_step = 0
        st.rerun()
with col_m: st.button("🎙️", key="p_mic")
     
render_parent_map()
     
c_btn1, c_btn2 = st.columns(2)
with c_btn1:
    if st.button("🗺️ 내 지도 보기", use_container_width=True, type="primary" if st.session_state.map_view == "my_map" else "secondary"):
        st.session_state.map_view = "my_map"
        st.rerun()
with c_btn2:
    if st.button("🧒 자녀 위치 관제", use_container_width=True, type="primary" if st.session_state.map_view == "child_map" else "secondary"):
        st.session_state.map_view = "child_map"
        st.rerun()

if st.session_state.demo_scenario == "2️⃣ 자녀가 집에서 멀어짐" and st.session_state.map_view == "child_map":
    st.write("---")
    st.markdown("##### 🎒 자녀가 앱에서 선택한 실시간 귀가 경로")
    
    chosen_route = st.radio(
        "경로 전환 시 해당 스케치 선으로 매핑 변경",
        options=["route_3", "route_1", "route_2"],
        format_func=lambda x: CHILD_ROUTES_DATA[x]["name"],
        horizontal=True, label_visibility="collapsed"
    )
    if chosen_route != st.session_state.selected_route_id:
        st.session_state.selected_route_id = chosen_route
        st.session_state.sim_step = 0 
        st.rerun()
        
    sim_c1, sim_c2 = st.columns(2)
    with sim_c1:
        if st.button("🚶 한 구간 이동", use_container_width=True, disabled=st.session_state.sim_step >= max_route_idx):
            st.session_state.sim_step += 1
            st.rerun()
    with sim_c2:
        if st.button("↩️ 경로 리셋", use_container_width=True):
            st.session_state.sim_step = 0
            st.rerun()
     
st.write("---")
col_title_area, col_menu_area = st.columns([8.5, 1.5])
with col_title_area:
    st.markdown('<div class="route-title">🚨 실시간 스마트 안심 관제</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="route-meta">안심 설정 지역 : {geofence_place}</div>', unsafe_allow_html=True)
with col_menu_area:
    with st.popover("⋮"):
        st.caption("⚙️ 안심구역 상세설정")
        st.text_input("위치 명칭", value="우리집")
        st.slider("감지 반경(m)", 20, 100, 50)

if st.session_state.demo_scenario == "2️⃣ 자녀가 집에서 멀어짐" and child_sharing:
    st.markdown(f"""
        <div class="score-badge-box">
            📈 <b>자녀 선택 경로 분석 정보</b><br>
            • {active_route['score']}<br>
            • {active_route['detail']}
        </div>
    """, unsafe_allow_html=True)
     
st.markdown(f'<div class="{alert_style}">{alert_text}</div>', unsafe_allow_html=True)
     
st.markdown(f"""
<div class="widget-container">
<div class="widget-box"><div class="widget-lbl">현재 날씨</div><div class="widget-val">☁️ 19°C</div></div>
<div class="widget-box"><div class="widget-lbl">현재 미세먼지</div><div class="widget-val">🟢 좋음 6</div></div>
</div>
<div class="widget-container">
<div class="widget-box"><div class="widget-lbl">실시간 관제</div><div class="widget-val" style="color:#2F5A96;">🟢 정상 작동</div></div>
<div class="widget-box"><div class="widget-lbl">자녀 공유 상태</div><div class="widget-val">{"⭕ 허용함" if child_sharing else "❌ 차단됨"}</div></div>
</div>
""", unsafe_allow_html=True)
