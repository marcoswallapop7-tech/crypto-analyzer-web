"""
ui/sections/lab.py

Laboratorio de estrategias: ejecutar un backtest individual, comparar
varias estrategias entre si, y optimizar parametros por grid search.
Todo sobre datos historicos - nunca ejecuta ninguna operacion real.
"""


import streamlit as st

from strategies.strategies import STRATEGIES, OPTIMIZABLE_PARAMS
from strategies.engine import run_backtest
from strategies.optimizer import compare_strategies, optimize_strategy
from database.database import save_backtest_result
from export.exporters import export_to_csv, export_to_excel, export_to_pdf
from ui.charts import build_equity_chart


def render_lab(df, symbol: str, timeframe: str, timeframe_label: str, colors: dict, cfg, level: str):
    st.header("🧪 Laboratorio de estrategias")
    st.caption("Simulacion sobre datos historicos. No ejecuta ninguna operacion real ni garantiza resultados futuros.")

    sub_tabs = st.tabs(["▶️ Backtest individual", "🔀 Comparar estrategias", "🎯 Optimizar parametros"]) \
        if level != "principiante" else st.tabs(["▶️ Backtest individual"])

    # --- Backtest individual ---
    with sub_tabs[0]:
        bt_col1, bt_col2, bt_col3 = st.columns(3)
        strategy_name = bt_col1.selectbox("Estrategia", list(STRATEGIES.keys()), key="lab_single_strategy")
        bt_capital = bt_col2.number_input("Capital inicial (simulado)", min_value=100.0, value=float(cfg.initial_capital), step=100.0, key="lab_capital")
        bt_fee = bt_col3.number_input("Comision (%)", min_value=0.0, value=float(cfg.fee_pct), step=0.05, key="lab_fee")

        if st.button("▶️ Ejecutar backtest", type="primary", key="run_single_backtest"):
            fn = STRATEGIES[strategy_name]
            signal = fn(df)
            result_df, metrics = run_backtest(df, signal, initial_capital=bt_capital, fee_pct=bt_fee, timeframe=timeframe)
            record_id = save_backtest_result(symbol, timeframe_label, strategy_name,
                                              {"fee_pct": bt_fee, "initial_capital": bt_capital}, metrics)
            st.session_state.last_backtest = {
                "result_df": result_df, "metrics": metrics, "symbol": symbol,
                "timeframe": timeframe_label, "strategy": strategy_name, "id": record_id, "signal": signal,
            }

        lb = st.session_state.get("last_backtest")
        if lb:
            metrics = lb["metrics"]
            result_df = lb["result_df"]

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Rentabilidad", f"{metrics.total_return_pct:+.2f}%")
            m2.metric("Buy & Hold", f"{metrics.buy_hold_return_pct:+.2f}%")
            m3.metric("CAGR", f"{metrics.cagr_pct:+.2f}%")
            m4.metric("Operaciones", metrics.num_trades)

            if level != "principiante":
                m5, m6, m7, m8 = st.columns(4)
                m5.metric("Win rate", f"{metrics.win_rate_pct:.1f}%")
                m6.metric("Profit factor", f"{metrics.profit_factor:.2f}")
                m7.metric("Max. drawdown", f"{metrics.max_drawdown_pct:.2f}%")
                m8.metric("Expectancy", f"{metrics.expectancy:+.3f}%")

                m9, m10, m11 = st.columns(3)
                m9.metric("Sharpe", f"{metrics.sharpe_ratio:.2f}")
                m10.metric("Sortino", f"{metrics.sortino_ratio:.2f}")
                m11.metric("Calmar", f"{metrics.calmar_ratio:.2f}")

            st.plotly_chart(build_equity_chart(result_df, colors), width="stretch")

            st.markdown("##### Exportar")
            exp1, exp2, exp3 = st.columns(3)
            exp1.download_button("⬇️ CSV", data=export_to_csv(result_df),
                                  file_name=f"backtest_{symbol.replace('/', '')}_{lb['id']}.csv",
                                  mime="text/csv", width="stretch", key="dl_csv_single")
            exp2.download_button("⬇️ Excel", data=export_to_excel(result_df, metrics, symbol, lb["strategy"]),
                                  file_name=f"backtest_{symbol.replace('/', '')}_{lb['id']}.xlsx",
                                  mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                  width="stretch", key="dl_xlsx_single")
            exp3.download_button("⬇️ PDF", data=export_to_pdf(result_df, metrics, symbol, lb["strategy"], lb["timeframe"]),
                                  file_name=f"backtest_{symbol.replace('/', '')}_{lb['id']}.pdf",
                                  mime="application/pdf", width="stretch", key="dl_pdf_single")

    if level == "principiante":
        return

    # --- Comparar estrategias ---
    with sub_tabs[1]:
        chosen = st.multiselect("Estrategias a comparar", list(STRATEGIES.keys()),
                                 default=list(STRATEGIES.keys())[:4], key="lab_compare_select")
        if st.button("🔀 Comparar", key="run_compare") and chosen:
            comparison = compare_strategies(df, chosen, initial_capital=cfg.initial_capital, fee_pct=cfg.fee_pct, timeframe=timeframe)
            st.dataframe(
                comparison[["Estrategia", "total_return_pct", "buy_hold_return_pct", "cagr_pct",
                            "sharpe_ratio", "sortino_ratio", "calmar_ratio", "max_drawdown_pct",
                            "win_rate_pct", "profit_factor", "num_trades"]],
                width="stretch", hide_index=True,
            )
            if not comparison.empty:
                st.caption(f"🏆 Mejor por rentabilidad: **{comparison.iloc[0]['Estrategia']}** ({comparison.iloc[0]['total_return_pct']:+.2f}%). "
                           "Resultado historico, no garantiza rendimiento futuro.")

    # --- Optimizar parametros ---
    with sub_tabs[2]:
        optimizable = [n for n in STRATEGIES if n in OPTIMIZABLE_PARAMS]
        if not optimizable:
            st.info("No hay estrategias con parametros optimizables configurados.")
        else:
            opt_strategy = st.selectbox("Estrategia a optimizar", optimizable, key="lab_opt_strategy")
            optimize_for = st.selectbox(
                "Optimizar para maximizar",
                ["total_return_pct", "sharpe_ratio", "sortino_ratio", "calmar_ratio", "profit_factor", "win_rate_pct"],
                key="lab_opt_metric",
            )
            if st.button("🎯 Optimizar", type="primary", key="run_optimize"):
                with st.spinner("Probando combinaciones de parametros..."):
                    grid, best = optimize_strategy(df, opt_strategy, initial_capital=cfg.initial_capital,
                                                     fee_pct=cfg.fee_pct, timeframe=timeframe, optimize_for=optimize_for)
                if best is None or grid.empty:
                    st.warning("No se pudo optimizar esta estrategia.")
                else:
                    st.success(f"Mejor combinacion encontrada: {best}")
                    st.caption("Optimizado sobre datos historicos (in-sample): no garantiza el mismo resultado en datos futuros.")
                    st.dataframe(grid.head(15), width="stretch", hide_index=True)
