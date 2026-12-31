"""CLI script for S2-1: Build audited Stage 2 dataset into results/runs/s2_1_dataset_build/."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from research.dataset import (
    ENV_FEATURES,
    NASA_SNAPSHOT_PATH,
    PHL_RAW_PATH,
    TSM_VALIDATED_PATH,
    build_audited_dataset,
)
from research.utils import BASE_DIR, sha256_file, write_run_manifest


OUT_DIR = BASE_DIR / "results" / "runs" / "s2_1_dataset_build"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now(tz=timezone.utc).isoformat()}] {msg}"
        print(line)
        log_lines.append(line)

    log("Building audited Stage 2 dataset (S2-1).")
    merged, audit_df, unmatched_df = build_audited_dataset()

    dataset_path = OUT_DIR / "audited_dataset.csv"
    audit_path = OUT_DIR / "match_audit.csv"
    unmatched_path = OUT_DIR / "unmatched_phl.csv"

    merged.to_csv(dataset_path, index=False)
    audit_df.to_csv(audit_path, index=False)
    unmatched_df.to_csv(unmatched_path, index=False)

    n_rows = int(len(merged))
    n_pos = int((merged["p_habitable"] == 1).sum())
    n_hosts = int(merged["hostname"].nunique())
    n_groups = int(merged["group_id"].nunique())
    n_pos_groups = int(merged.loc[merged["p_habitable"] == 1, "group_id"].nunique())
    n_has_tsm = int(merged["has_tsm"].sum())
    n_pos_tsm = int(merged.loc[merged["p_habitable"] == 1, "has_tsm"].sum())

    log(f"Built audited_dataset.csv: rows={n_rows}, pos={n_pos}, hosts={n_hosts}, groups={n_groups}, pos_groups={n_pos_groups}")
    log(f"TSM left-join coverage: has_tsm={n_has_tsm}/{n_rows} (positives with TSM={n_pos_tsm}/{n_pos})")
    log(f"Match tiers: {audit_df['match_tier'].value_counts().to_dict()}")
    log(f"Physical mismatch flags: {int(audit_df['physical_flag'].sum())}")

    summary_lines = [
        "# S2-1 Audited Dataset Build Summary",
        "",
        f"- **Command:** `.sr/bin/python -m research.build_dataset`",
        f"- **Output CSV:** `results/runs/s2_1_dataset_build/audited_dataset.csv` (`sha256`: `{sha256_file(dataset_path)}`)",
        f"- **Rows:** {n_rows} (`p_habitable=1`: {n_pos}, `0`: {n_rows - n_pos})",
        f"- **Unique `hostname`:** {n_hosts}; **Unique `group_id`:** {n_groups} (positive groups: {n_pos_groups})",
        f"- **TSM coverage (left join):** {n_has_tsm}/{n_rows} total ({n_pos_tsm}/{n_pos} positives)",
        f"- **Env-12 missingness check:** `{merged[ENV_FEATURES].isna().sum().to_dict()}`",
        "",
    ]
    (OUT_DIR / "dataset_build_report.md").write_text("\n".join(summary_lines), encoding="utf-8")

    write_run_manifest(
        OUT_DIR,
        run_id="s2_1_dataset_build",
        task_id="S2-1",
        command=".sr/bin/python -m research.build_dataset",
        config={"tsm_join": "left_on_pl_name", "group_id": "normalize_group_id"},
        seeds=[],
        input_paths=[PHL_RAW_PATH, NASA_SNAPSHOT_PATH, TSM_VALIDATED_PATH],
        extra={
            "output_sha256": sha256_file(dataset_path),
            "rows": n_rows,
            "positives": n_pos,
            "groups": n_groups,
            "positive_groups": n_pos_groups,
        },
    )
    (OUT_DIR / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
