import streamlit as st
import pandas as pd
from io import BytesIO

# --- Configuração da Página (Título e Ícone) ---
st.set_page_config(
    page_title="Calculadora de Fitas",
    page_icon="🪚",
    layout="centered"
)

# --- Estilo CSS (Opcional, para deixar a coluna de texto bonita) ---
st.markdown("""
    <style>
    div[data-testid="stDataFrameResizable"] {
        width: 100%;
    }
    </style>
""", unsafe_allow_html=True)

# --- Título e Cabeçalho ---
st.title("🪚 Calculadora de Fita de Borda")
st.write("Ferramenta para cálculo rápido de metragem linear.")

# --- Barra Lateral (Configurações) ---
with st.sidebar:
    st.header("⚙️ Ajustes")
    margem_input = st.slider("Margem de Segurança (%)", 0, 30, 10)
    margem_seguranca = margem_input / 100
    preco_metro = st.number_input("Custo do metro (R$)", min_value=0.0, step=0.10)

# --- Função de Cálculo ---
def calcular_dataframe(df):
    """
    Recebe o DataFrame pronto e calcula os totais.
    """
    # Garante que os números são números
    cols_num = ['Comprimento', 'Largura', 'Qtd']
    for col in cols_num:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    # Lógica Matemática: (Comp * C1) + (Comp * C2) + (Larg * L1) + (Larg * L2)
    df['Total_Peca_mm'] = (
        (df['Comprimento'] * df['C1'].astype(int)) +
        (df['Comprimento'] * df['C2'].astype(int)) +
        (df['Largura'] * df['L1'].astype(int)) +
        (df['Largura'] * df['L2'].astype(int))
    ) * df['Qtd']

    total_mm = df['Total_Peca_mm'].sum()
    return total_mm, df

# --- Função para Limpar CSV e Ler Nomes ---
def processar_upload_csv(uploaded_file):
    try:
        df = pd.read_csv(uploaded_file, sep=None, engine='python')
        
        # Padroniza colunas (remove espaços e põe minúsculo)
        df.columns = df.columns.str.strip().str.lower()
        
        df_limpo = pd.DataFrame()
        
        # 1. TENTA ACHAR O NOME DA PEÇA
        # Procura por colunas comuns de nome
        col_nome_encontrada = None
        possiveis_nomes = ['peca', 'peça', 'nome', 'descricao', 'descrição', 'item', 'label']
        
        for nome in possiveis_nomes:
            if nome in df.columns:
                col_nome_encontrada = nome
                break
        
        if col_nome_encontrada:
            df_limpo['Peça'] = df[col_nome_encontrada]
        else:
            # Se não achar, cria nomes genéricos (Peça 1, Peça 2...)
            df_limpo['Peça'] = ["Peça " + str(i+1) for i in range(len(df))]

        # 2. Mapeamento das medidas
        df_limpo['Comprimento'] = df.get('comprimento', 0)
        df_limpo['Largura'] = df.get('largura', 0)
        
        # 3. Quantidade
        if 'quantidade' in df.columns:
            df_limpo['Qtd'] = df['quantidade']
        elif 'qtd' in df.columns:
            df_limpo['Qtd'] = df['qtd']
        else:
            df_limpo['Qtd'] = 1

        # 4. Lógica das fitas
        def is_true(val):
            return str(val).lower().strip() in ['s', 'x', 'sim', '1', 'true', 'v']

        for borda in ['c1', 'c2', 'l1', 'l2']:
            col_origem = df.get(borda, pd.Series(['n']*len(df)))
            df_limpo[borda.upper()] = col_origem.apply(is_true)

        return df_limpo
    
    except Exception as e:
        st.error(f"Erro ao processar o arquivo: {e}")
        return None

# --- Interface Principal (Abas) ---
tab1, tab2 = st.tabs(["📝 Digitação Manual", "📂 Importar Planilha"])

df_trabalho = None 

# === ABA 1: MANUAL ===
with tab1:
    st.info("Adicione linhas na tabela abaixo.")
    
    # Estrutura com a coluna PEÇA adicionada
    estrutura_vazia = pd.DataFrame([
        {"Peça": "Lateral Esq", "Comprimento": 0, "Largura": 0, "Qtd": 1, "C1": False, "C2": False, "L1": False, "L2": False}
    ])
    # Remove a linha de exemplo para iniciar limpo, mantendo a estrutura
    estrutura_vazia = estrutura_vazia.iloc[0:0] 

    # Editor de Dados
    df_manual = st.data_editor(
        estrutura_vazia,
        num_rows="dynamic",
        column_order=("Peça", "Comprimento", "Largura", "Qtd", "C1", "C2", "L1", "L2"), # Força ordem visual
        column_config={
            "Peça": st.column_config.TextColumn("Nome da Peça", width="medium"),
            "C1": st.column_config.CheckboxColumn("C1", help="Comp 1", width="small"),
            "C2": st.column_config.CheckboxColumn("C2", help="Comp 2", width="small"),
            "L1": st.column_config.CheckboxColumn("L1", help="Larg 1", width="small"),
            "L2": st.column_config.CheckboxColumn("L2", help="Larg 2", width="small"),
            "Qtd": st.column_config.NumberColumn("Qtd", min_value=1, format="%d"),
            "Comprimento": st.column_config.NumberColumn("Comp (mm)", format="%d"),
            "Largura": st.column_config.NumberColumn("Larg (mm)", format="%d"),
        },
        use_container_width=True
    )
    
    if not df_manual.empty:
        df_trabalho = df_manual

# === ABA 2: IMPORTAR ===
with tab2:
    st.write("O CSV pode ter colunas: `Peça`, `Comprimento`, `Largura`, `Qtd`, `C1`...")
    arquivo = st.file_uploader("Arraste seu CSV aqui", type=["csv"])
    
    if arquivo:
        df_processado = processar_upload_csv(arquivo)
        if df_processado is not None:
            st.success("Arquivo carregado! Verifique e edite se necessário:")
            
            df_trabalho = st.data_editor(
                df_processado, 
                num_rows="dynamic",
                column_order=("Peça", "Comprimento", "Largura", "Qtd", "C1", "C2", "L1", "L2"),
                column_config={
                    "Peça": st.column_config.TextColumn("Nome da Peça", width="medium"),
                },
                use_container_width=True
            )

# --- Exibição dos Resultados ---
st.divider()

if df_trabalho is not None and not df_trabalho.empty:
    
    # Realiza o cálculo
    total_mm, df_resultado = calcular_dataframe(df_trabalho)
    
    if total_mm > 0:
        total_metros = total_mm / 1000
        total_final = total_metros * (1 + margem_seguranca)
        custo = total_final * preco_metro

        st.subheader("📊 Resultado Final")
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Metragem Exata", f"{total_metros:.2f} m")
        col2.metric("Comprar (c/ Margem)", f"{total_final:.2f} m", delta=f"+{margem_input}%")
        col3.metric("Custo Estimado", f"R$ {custo:.2f}")

        # Botão para baixar o CSV calculado (Com UTF-8-SIG para acentos funcionarem no Excel)
        csv_convertido = df_resultado.to_csv(index=False, sep=';', encoding='utf-8-sig').encode('utf-8-sig')
        
        st.download_button(
            label="📥 Baixar Relatório Calculado",
            data=csv_convertido,
            file_name="relatorio_fitas_com_nomes.csv",
            mime="text/csv"
        )
    else:
        st.warning("Preencha as medidas para ver o resultado.")
