"""Read-only human approval panel for the governed T05 baseline."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path


def approval_summary(baseline: dict, decision: dict | None = None) -> dict:
    if not isinstance(baseline,dict):
        raise ValueError("Manifesto inválido")
    status=baseline.get("status", "unknown")
    human=baseline.get("human_approval") or {}
    recorded=bool(human.get("approved") is True)
    decision_valid=bool(decision and decision.get("decision")=="approved" and decision.get("approved") is True and decision.get("reviewer") and decision.get("reviewed_at_utc"))
    # A separate approval record is never sufficient to override a pending baseline.
    approved=status=="validated" and recorded and decision_valid
    return {
        "baseline_id":baseline.get("baseline_id","não identificado"),
        "status":status,
        "approved":approved,
        "reviewer":(decision or {}).get("reviewer") or human.get("reviewer"),
        "evidence":human.get("evidence_document") or "T13_1_FORMAL_VALIDATION.md",
        "reference_partition":baseline.get("reference_partition","X_dev"),
        "independent_from_training":baseline.get("independent_from_training"),
        "scores_in_sample":baseline.get("scores_in_sample"),
        "upstream_version":(baseline.get("provenance") or {}).get("dataset_version"),
        "decision":(decision or {}).get("decision","deferred"),
    }


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def render_baseline_approval(manifest_path: str | Path, decision_path: str | Path | None = None):
    import streamlit as st
    st.subheader(":material/verified_user: Governança da baseline T05")
    manifest_path=Path(manifest_path)
    if not manifest_path.is_file():
        st.warning("Manifesto da baseline não encontrado. Nenhuma aprovação pode ser inferida.")
        return
    try:
        baseline=load_json(manifest_path)
        decision=load_json(Path(decision_path)) if decision_path and Path(decision_path).is_file() else None
        summary=approval_summary(baseline,decision)
    except (ValueError, OSError, TypeError) as exc:
        st.error(f"Não foi possível ler o registro de governança: {exc}")
        return
    if summary["approved"]:
        st.success("Baseline validada com aprovação humana registrada.")
    else:
        st.warning("Baseline pendente de aprovação humana. Uso demonstrativo, não homologado.")
    a,b,c=st.columns(3)
    a.metric("Estado do manifesto",summary["status"])
    b.metric("Decisão registrada",summary["decision"])
    c.metric("Aprovação efetiva","Sim" if summary["approved"] else "Não")
    st.caption(f"Baseline: {summary['baseline_id']} | Referência: {summary['reference_partition']}")
    st.info("X_dev participa do desenvolvimento do T05; os scores de referência são in-sample. Drift não demonstra degradação preditiva.")
    with st.expander("Evidências e limitações",expanded=False):
        st.write("Revisor:",summary["reviewer"] or "Não registrado")
        st.write("Documento de evidências:",summary["evidence"])
        st.write("Versão upstream:",summary["upstream_version"] or "Não identificada")
        st.write("Independente do treinamento:",summary["independent_from_training"])
        st.write("Scores in-sample:",summary["scores_in_sample"])
        st.write("Hash SHA-256 do manifesto:",hashlib.sha256(manifest_path.read_bytes()).hexdigest())
    st.caption("Este painel é somente leitura: não concede aprovação nem altera o manifesto.")
