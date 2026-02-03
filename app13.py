import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
import math

# ページ設定：スマホで見た時にちょうど良い幅にする
st.set_page_config(page_title="本のリサーチリスト", layout="centered")

# --- 1. Googleスプレッドシート接続 ---
# Streamlit CloudのSecretsに設定した情報を使って接続します
conn = st.connection("gsheets", type=GSheetsConnection)

# データを読み込む（読み込みに失敗した場合は空の表を作成）
try:
    # ttl=0にすることで、常に最新のスプレッドシート情報を取得します
    df = conn.read(worksheet="シート1", ttl=0)
except:
    df = pd.DataFrame(columns=["巻", "ページ", "内容"])

st.title("📚 蓄積型・本のリサーチリスト")
st.write("入力したデータはスプレッドシートに保存され、消えません。")

# --- 2. 入力フォーム ---
with st.form("input_form", clear_on_submit=True):
    c1, c2 = st.columns(2)
    with c1:
        vol = st.number_input("巻", min_value=1, step=1, value=1)
    with c2:
        page = st.number_input("ページ", min_value=1, step=1, value=1)
    
    text = st.text_input("引用・メモの一文")
    submit = st.form_submit_button("スプレッドシートに保存 💾")

if submit and text:
    # 新しいデータを作成
    new_data = pd.DataFrame([{"巻": vol, "ページ": page, "内容": text}])
    # 今あるデータの下にくっつける
    updated_df = pd.concat([df, new_data], ignore_index=True)
    # スプレッドシートを丸ごと更新
    conn.update(worksheet="シート1", data=updated_df)
    st.success("保存完了！")
    st.rerun()

# --- 3. 表示エリア（ページめくり機能） ---
if not df.empty:
    st.divider()
    
    # 【自動並び替え】巻順、その次にページ順
    df_sorted = df.sort_values(by=["巻", "ページ"]).reset_index(drop=True)
    
    # --- ページめくりの計算 ---
    rows_per_page = 20  # 1ページに表示する件数
    total_data = len(df_sorted)
    total_pages = math.ceil(total_data / rows_per_page)
    
    # ページ選択（スマホで押しやすい数字入力）
    st.subheader("📋 登録リスト")
    current_page = st.number_input(f"ページ (全{total_pages}ページ中)", min_value=1, max_value=total_pages, step=1)
    
    # 表示するデータの範囲を切り出す
    start_idx = (current_page - 1) * rows_per_page
    end_idx = start_idx + rows_per_page
    display_df = df_sorted.iloc[start_idx:end_idx]
    
    # 表を表示（インデックスを隠してスッキリ）
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    st.write(f"現在の総登録数: {total_data} 件")

    # --- 4. 削除機能（一部分だけ削除） ---
    with st.expander("🗑️ データを1件選んで削除"):
        # 削除したい行を特定するための選択（ここでは内容の冒頭を表示）
        del_options = [f"{i+1}: {row['巻']}巻 {row['ページ']}P - {row['内容'][:10]}..." for i, row in df_sorted.iterrows()]
        target_label = st.selectbox("削除するデータを選択", options=del_options)
        
        if st.button("削除を実行する"):
            # 選択されたインデックスを取得して削除
            target_idx = int(target_label.split(":")[0]) - 1
            df_dropped = df_sorted.drop(df_sorted.index[target_idx])
            conn.update(worksheet="シート1", data=df_dropped)
            st.success("削除しました。")
            st.rerun()

else:
    st.info("まだデータがありません。上のフォームから入力してください！")
    