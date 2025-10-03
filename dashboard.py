import pandas as pd
import streamlit as st
import plotly.express as px

# --- Configurações Iniciais e Carregamento dos Dados ---
st.set_page_config(layout="wide")

@st.cache_data
def carregar_dados():
    df = pd.read_excel('Mobilidade Urbana.xlsx')
    
    # --- CORREÇÃO PRINCIPAL AQUI ---
    # Garantimos que a coluna 'Hora' seja tratada como texto primeiro, depois convertida para datetime
    # e então extraímos apenas o NÚMERO da hora. Isso resolve o conflito de tipos.
    # O 'errors='coerce'' transforma qualquer valor que não seja uma hora válida em nulo (NaN).
    df['Hora'] = pd.to_datetime(df['Hora'].astype(str), errors='coerce').dt.hour
    
    # Removemos linhas que possam ter tido problemas na conversão da hora
    df.dropna(subset=['Hora'], inplace=True)
    
    # Convertemos a hora para inteiro para ter certeza
    df['Hora'] = df['Hora'].astype(int)
    
    return df

df = carregar_dados()

# --- Barra Lateral de Filtros (Sidebar) ---
st.sidebar.header('Filtros para Análise de Tráfego')

# Os filtros agora funcionarão, pois tanto o slider quanto a coluna 'Hora' usam números inteiros.
lista_ruas = df['Rua/Avenida'].unique().tolist()
ruas_selecionadas = st.sidebar.multiselect(
    'Selecione a(s) Rua(s)/Avenida(s):',
    lista_ruas,
    default=lista_ruas
)

lista_tipos_veiculo = df['Tipo de veículo'].unique().tolist()
tipos_veiculo_selecionados = st.sidebar.multiselect(
    'Selecione o(s) Tipo(s) de Veículo:',
    lista_tipos_veiculo,
    default=lista_tipos_veiculo
)

hora_selecionada = st.sidebar.slider(
    'Selecione um intervalo de horas:',
    min_value=int(df['Hora'].min()),
    max_value=int(df['Hora'].max()),
    value=(int(df['Hora'].min()), int(df['Hora'].max()))
)

lista_ocorrencias = df['Ocorrência'].unique().tolist()
lista_ocorrencias.insert(0, "Todas")
ocorrencia_selecionada = st.sidebar.selectbox(
    'Selecione a Ocorrência:',
    lista_ocorrencias
)

# --- Filtragem Dinâmica dos Dados ---
df_filtrado = df[
    (df['Rua/Avenida'].isin(ruas_selecionadas)) &
    (df['Tipo de veículo'].isin(tipos_veiculo_selecionados)) &
    (df['Hora'].between(hora_selecionada[0], hora_selecionada[1])) # Esta linha agora funciona
]

if ocorrencia_selecionada != "Todas":
    df_filtrado = df_filtrado[df_filtrado['Ocorrência'] == ocorrencia_selecionada]


# --- Página Principal do Dashboard ---
st.title('Dashboard de Análise de Mobilidade Urbana')
st.markdown("Utilize os filtros na barra lateral à esquerda para explorar os dados.")

# --- Alertas e KPIs (Indicadores Chave) ---
st.header("Análise Rápida (Horários Críticos)")

if not df_filtrado.empty:
    total_veiculos = df_filtrado['Veículos por minuto'].sum()
    horario_pico = df_filtrado.groupby('Hora')['Veículos por minuto'].sum().idxmax()
    rua_congestionada = df_filtrado.groupby('Rua/Avenida')['Veículos por minuto'].sum().idxmax()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total de Veículos (na seleção)", f"{total_veiculos:,}".replace(",", "."))
    col2.metric("Horário de Pico (na seleção)", f"{horario_pico}:00h")
    col3.metric("Rua Mais Movimentada (na seleção)", rua_congestionada)
else:
    st.warning("Nenhum dado encontrado para os filtros selecionados.")

# --- Visualizações de Dados ---
if not df_filtrado.empty:
    st.header("Gráficos e Detalhes")

    # Gráfico 1: Fluxo de veículos por hora
    st.subheader("Fluxo de Veículos por Hora do Dia")
    fluxo_por_hora = df_filtrado.groupby('Hora')['Veículos por minuto'].sum().reset_index()
    fig_linha = px.line(fluxo_por_hora, x='Hora', y='Veículos por minuto', markers=True,
                        labels={'Hora': 'Hora do Dia', 'Veículos por minuto': 'Total de Veículos'})
    st.plotly_chart(fig_linha, use_container_width=True)

    # Gráfico 2: Heatmap de Congestionamento
    st.subheader("Heatmap: Pontos e Horários de Maior Congestionamento")
    heatmap_data = df_filtrado.pivot_table(
        index='Hora',
        columns='Rua/Avenida',
        values='Veículos por minuto',
        aggfunc='sum'
    ).fillna(0)

    fig_heatmap = px.imshow(heatmap_data, text_auto=True, aspect="auto",
                            labels=dict(x="Rua/Avenida", y="Hora do Dia", color="Veículos/Minuto"),
                            title="Congestionamento por Hora e Local")
    st.plotly_chart(fig_heatmap, use_container_width=True)

    # Tabela de Dados Detalhados
    st.subheader("Dados Detalhados da Seleção")
    st.dataframe(
    df_filtrado,
    column_config={
        "Data": st.column_config.DatetimeColumn(
            "Data",  # O nome que aparecerá no cabeçalho da tabela
            format="DD/MM/YYYY",  # O formato desejado
        ),
        # Podemos aproveitar e formatar a coluna Hora também, se quisermos
        "Hora": st.column_config.NumberColumn(
            "Hora",
            format="%d h" # Exibirá o número da hora seguido de "h"
        )
    },
    use_container_width=True,
    hide_index=True
)