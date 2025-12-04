import streamlit as st
import pandas as pd
from io import BytesIO

# --- Configuração da Página (Título e Ícone) ---
st.set_page_config(
    page_title="Calculadora de Fitas",
    page_icon="🪚",
    layout="centered" # "wide" usa a tela toda, "centered" é melhor para celular
)

# --- Título e Cabeçalho ---
st.title("🪚 Calculadora de Fita de Borda")
st.write("Ferramenta para cálculo rápido de metragem linear.")

# --- Barra Lateral (Configurações) ---
with st.sidebar:
    st.header("⚙️ Ajustes")
    margem_input = st.slider("Margem de Segurança (%)", 0, 30, 10)
    margem_seguranca = margem_input / 100
    preco_metro = st.number_input("Custo do metro (R$)", min_value=0.0, step=0.10)

# --- Função de Cálculo (Adaptada do seu código para DataFrame) ---
def calcular_dataframe(df):
    """
    Recebe o DataFrame pronto e calcula os totais usando a lógica vetorial do Pandas
    (mais rápido que 'for' e ideal para o Streamlit)
    """
    # Garante que os números são números
    cols_num = ['Comprimento', 'Largura', 'Qtd']
    for col in cols_num:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    # Lógica Matemática: (Comp * C1) + (Comp * C2) + (Larg * L1) + (Larg * L2)
    # Multiplicamos pelo .astype(int) porque True vira 1 e False vira 0
    df['Total_Peca_mm'] = (
        (df['Comprimento'] * df['C1'].astype(int)) +
        (df['Comprimento'] * df['C2'].astype(int)) +
        (df['Largura'] * df['L1'].astype(int)) +
        (df['Largura'] * df['L2'].astype(int))
    ) * df['Qtd']

    total_mm = df['Total_Peca_mm'].sum()
    return total_mm, df

# --- Função para Limpar CSV (Sua lógica robusta) ---
def processar_upload_csv(uploaded_file):
    try:
        # Pandas detecta separador automaticamente
        df = pd.read_csv(uploaded_file, sep=None, engine='python')
        
        # Padroniza colunas (remove espaços e põe minúsculo)
        df.columns = df.columns.str.strip().str.lower()
        
        # Cria um novo DF limpo para o editor visual
        df_limpo = pd.DataFrame()
        
        # Mapeamento seguro das colunas (Sua lógica de .get)
        df_limpo['Comprimento'] = df.get('comprimento', 0)
        df_limpo['Largura'] = df.get('largura', 0)
        
        # Tenta pegar 'quantidade' ou 'qtd'
        if 'quantidade' in df.columns:
            df_limpo['Qtd'] = df['quantidade']
        elif 'qtd' in df.columns:
            df_limpo['Qtd'] = df['qtd']
        else:
            df_limpo['Qtd'] = 1

        # Função auxiliar para converter 's', 'x', '1' em True/False
        def is_true(val):
            return str(val).lower().strip() in ['s', 'x', 'sim', '1', 'true', 'v']

        # Aplica a conversão para as colunas de borda
        for borda in ['c1', 'c2', 'l1', 'l2']:
            # Pega a coluna do csv original ou cria com 'n' se não existir
            col_origem = df.get(borda, pd.Series(['n']*len(df)))
            # Aplica a função e salva no DF limpo com letra maiúscula (bonito)
            df_limpo[borda.upper()] = col_origem.apply(is_true)

        return df_limpo
    
    except Exception as e:
        st.error(f"Erro ao processar o arquivo: {e}")
        return None

# --- Interface Principal (Abas) ---
tab1, tab2 = st.tabs(["📝 Digitação Manual", "📂 Importar Planilha"])

df_trabalho = None # Variável que vai guardar os dados para cálculo

# === ABA 1: MANUAL ===
with tab1:
    st.info("Adicione linhas na tabela abaixo e marque as caixas para fitar.")
    
    # Cria uma estrutura vazia inicial
    estrutura_vazia = pd.DataFrame(columns=['Comprimento', 'Largura', 'Qtd', 'C1', 'C2', 'L1', 'L2'])
    
    # Editor de Dados (Tabela Editável)
    df_manual = st.data_editor(
        estrutura_vazia,
        num_rows="dynamic", # Permite adicionar linhas
        column_config={
            "C1": st.column_config.CheckboxColumn("C1", help="Comprimento 1", default=False),
            "C2": st.column_config.CheckboxColumn("C2", help="Comprimento 2", default=False),
            "L1": st.column_config.CheckboxColumn("L1", help="Largura 1", default=False),
            "L2": st.column_config.CheckboxColumn("L2", help="Largura 2", default=False),
            "Qtd": st.column_config.NumberColumn("Qtd", min_value=1, step=1, format="%d"),
        },
        use_container_width=True
    )
    
    if not df_manual.empty:
        df_trabalho = df_manual

# === ABA 2: IMPORTAR ===
with tab2:
    st.write("O arquivo deve ter colunas: `Comprimento`, `Largura`, `Qtd`, `C1`, `C2`...")
    arquivo = st.file_uploader("Arraste seu CSV aqui", type=["csv"])
    
    if arquivo:
        df_processado = processar_upload_csv(arquivo)
        if df_processado is not None:
            st.success("Arquivo carregado! Verifique e edite se necessário:")
            # Permite editar mesmo após importar (caso queira corrigir algo)
            df_trabalho = st.data_editor(
                df_processado, 
                num_rows="dynamic",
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
        
        # Mostra em 3 colunas (Responsivo: no celular vira uma embaixo da outra)
        col1, col2, col3 = st.columns(3)
        col1.metric("Metragem Exata", f"{total_metros:.2f} m")
        col2.metric("Comprar (c/ Margem)", f"{total_final:.2f} m", delta=f"+{margem_input}%")
        col3.metric("Custo Estimado", f"R$ {custo:.2f}")

        # Botão para baixar o CSV calculado
        csv_convertido = df_resultado.to_csv(index=False, sep=';').encode('utf-8')
        
        st.download_button(
            label="📥 Baixar Relatório Calculado",
            data=csv_convertido,
            file_name="relatorio_fitas.csv",
            mime="text/csv"
        )
    else:
        st.warning("Preencha as medidas para ver o resultado.")