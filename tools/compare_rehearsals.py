"""Compare two local FlexGPU v2 or v3 reports without opening TouchDesigner."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from touchdesigner import show_readiness_runtime as runtime
from touchdesigner import show_performance_runtime as performance


MAX_BYTES = 4 * 1024 * 1024
MIN_SAMPLES = 20
MIN_COVERAGE_PCT = 80
MIN_DURATION_RATIO = 0.90
SETTINGS = ("profile", "provider", "display_mode", "wall_size")
SETTING_LABELS = ("GPU profile", "geometry provider", "wall layout", "wall resolution")
TIMING_FIELDS = (
    ("frame_time_ms", "sampled_frame_interval_p95_ms", "Frame interval p95 (ms)"),
    ("geometry_age_ms", "sampled_geometry_age_p95_ms", "Geometry age p95 (ms)"),
)
MONITOR_FIELDS = (
    ("fps", "sampled_fps_mean", "Mean sampled TD FPS"),
    ("gpu_memory_mb", "sampled_gpu_memory_peak_mb", "Peak GPU memory (MB)"),
    ("geometry_roundtrip_ms", "sampled_geometry_roundtrip_p95_ms", "Geometry round trip p95 (ms)"),
)
WORKLOAD = runtime.WORKLOAD
LIMITATIONS = (
    "Frame timing, freshness, and recovery are sampled metadata, not exact downtime or GPU latency.",
    "Use the same source, generator settings, and rehearsal actions. Reports cannot verify those, wall visuals, or thermal performance.",
)


class ReportError(ValueError):
    """Invalid input; messages must not reproduce local paths or report contents."""


def _number(value, label, *, maximum=math.inf, nullable=False):
    if value is None and nullable:
        return None
    if type(value) in (int, float) and 0 <= value <= maximum:
        try:
            if math.isfinite(value):
                return float(value)
        except OverflowError:
            pass
    raise ReportError(f"Invalid {label}.")


def _choice(value, choices, label):
    if isinstance(value, str) and (value == "unknown" or value in choices):
        return value
    raise ReportError(f"Invalid {label}.")


def _row(value, elapsed, previous, monitored, diagnostic=False):
    if not isinstance(value, dict) or not isinstance(value.get("code"), str) or not value["code"]:
        raise ReportError("Invalid readiness sample.")
    stamp = _number(value.get("elapsed_s"), "sample time", maximum=elapsed)
    # The recorder emits at most one sample per second and rounds timestamps.
    if previous is not None and stamp - previous < runtime.INTERVAL_SECONDS - 0.00101:
        raise ReportError("Sample times are out of order or too close together.")
    size = value.get("wall_size")
    if (not isinstance(size, list) or len(size) != 2
            or any(v is not None and (type(v) is not int or not 0 <= v <= 65536) for v in size)):
        raise ReportError("Invalid sampled wall resolution.")
    extra = {}
    if monitored:
        try:
            workload = runtime.checked_workload(value.get("workload"))
        except ValueError as exc:
            raise ReportError(str(exc)) from None
        extra = dict(workload=workload,
                     fps=_number(value.get("fps"), "TD FPS", maximum=10000, nullable=True),
                     gpu_memory_mb=_number(value.get("gpu_memory_mb"), "GPU memory", maximum=1048576, nullable=True),
                     geometry_roundtrip_ms=_number(value.get("geometry_roundtrip_ms"), "round trip", nullable=True))
    elif "workload" in value:
        raise ReportError("Monitor samples require a v3 report.")
    if diagnostic:
        if value.get("profile") != performance.PROFILE:
            raise ReportError("Performance data requires the 3080 profile.")
        for key, limit in performance.LIMITS.items():
            extra[key] = _number(value.get(key), key, maximum=limit, nullable=True)
        for key in performance.FLAGS:
            if value.get(key) is not None and type(value[key]) is not bool:
                raise ReportError("Invalid thermal flag.")
            extra[key] = value.get(key)
        if (extra["gpu_used_mb"] or 0) > (extra["gpu_total_mb"] or 0):
            raise ReportError("Invalid device memory usage.")
    return dict(
        elapsed_s=stamp, code=value["code"], wall_size=tuple(size),
        profile=_choice(value.get("profile"), runtime.PROFILES, "GPU profile"),
        provider=_choice(value.get("provider"), runtime.BRIDGES, "geometry provider"),
        display_mode=_choice(value.get("display_mode"), runtime.WALLS, "wall layout"),
        **{key: _number(value.get(key), label, nullable=True) for key, _, label in TIMING_FIELDS},
        **extra,
    )


def summarize(report):
    """Recalculate metrics from validated samples and marks, not cached totals."""
    if not isinstance(report, dict) or report.get("version") not in (runtime.REPORT_VERSION, runtime.MONITOR_REPORT_VERSION):
        raise ReportError("Expected a FlexGPU v2 or v3 rehearsal report. Export a new rehearsal if needed.")
    monitored = report["version"] == runtime.MONITOR_REPORT_VERSION
    diagnostic = "performance_version" in report
    if diagnostic and (not monitored or report["performance_version"] != performance.VERSION):
        raise ReportError("Unsupported Performance report.")
    if report.get("live_visual_acceptance") is not False:
        raise ReportError("Expected a metadata-only rehearsal report.")
    duration = report.get("requested_duration_s")
    if type(duration) is not int or not 2 <= duration <= 3600:
        raise ReportError("Invalid requested rehearsal duration.")
    elapsed = _number(report.get("elapsed_s"), "elapsed rehearsal time", maximum=duration)
    rows, events = report.get("samples"), report.get("events")
    count = report.get("sample_count")
    if (not isinstance(rows, list) or type(count) is not int
            or count != len(rows) or count > math.ceil(duration / runtime.INTERVAL_SECONDS)):
        raise ReportError("Invalid rehearsal sample count.")
    if not isinstance(events, list) or len(events) > runtime.MAX_EVENTS:
        raise ReportError("Invalid rehearsal event count.")

    run = runtime.Rehearsal(0, duration)
    previous = None
    for value in rows:
        sample = _row(value, elapsed, previous, monitored, diagnostic)
        run.rows.append(sample)
        previous = sample["elapsed_s"]

    previous = 0
    for event in events:
        kind = event.get("kind") if isinstance(event, dict) else None
        if not isinstance(kind, str) or kind not in runtime.EVENTS:
            raise ReportError("Invalid rehearsal event kind.")
        stamp = _number(event.get("elapsed_s"), "event time", maximum=elapsed)
        if stamp < previous:
            raise ReportError("Rehearsal event times are out of order.")
        run.events.append(dict(kind=kind, elapsed_s=stamp))
        previous = stamp

    stats = run.finish(elapsed)
    opportunities = math.ceil(elapsed / runtime.INTERVAL_SECONDS)
    coverage = min(count / opportunities, 1) * 100 if opportunities else 0
    scope, issues = {}, []
    for key, label in zip(SETTINGS, SETTING_LABELS):
        values = {row[key] for row in run.rows}
        value = next(iter(values)) if len(values) == 1 else None
        known = value is not None and value != "unknown" and (key != "wall_size" or all(value))
        scope[key] = value if known else None
        if not known:
            reason = "changed during the run" if len(values) > 1 else "was not verified"
            issues.append(f"{label} {reason}.")
    if count < MIN_SAMPLES or coverage < MIN_COVERAGE_PCT:
        issues.append(f"Need at least {MIN_SAMPLES} samples and {MIN_COVERAGE_PCT}% sampling coverage.")
    live = stats["observed_live_samples"]
    stale = stats["geometry_stale_samples"]
    if not live:
        issues.append("No samples showed advancing live geometry and wall feeds.")

    if monitored:
        for key, label in WORKLOAD.items():
            values = {(row["workload"] or {}).get(key) for row in run.rows}
            scope[key] = next(iter(values)) if len(values) == 1 else None
            if scope[key] is None:
                reason = "changed during the run" if len(values) > 1 else "was not verified"
                issues.append(f"{label} {reason}.")
    metrics = TIMING_FIELDS + (MONITOR_FIELDS if monitored else ())
    counts = {metric: sum(row[key] is not None for row in run.rows) for key, metric, _ in metrics}
    if diagnostic:
        measured, available = performance.statistics(run.rows)
        counts.update(available)
        stats.update(measured)
        metrics += performance.METRICS
    return dict(
        report_version=report["version"], diagnostic=diagnostic,
        settings=scope, elapsed_s=elapsed, sample_count=count, coverage_pct=round(coverage, 2),
        live_samples=live, live_sample_pct=round(100 * live / count, 2) if count else None,
        stale_samples=stale, stale_sample_pct=round(100 * stale / count, 2) if count else None,
        timing_sample_counts=counts,
        recovery_seconds=[entry["seconds_to_observed_live"] for entry in stats["worker_recoveries"]],
        issues=issues, **{metric: stats.get(metric) for _, metric, _ in metrics},
    )


def compare(baseline, candidate, *, allow_provider_change=False, expected_profile=None,
            expected_provider=None, require_monitor=False):
    if expected_profile is not None and expected_profile not in runtime.PROFILES:
        raise ReportError("Choose a supported expected GPU profile.")
    if expected_provider is not None:
        if not isinstance(expected_provider, str) or expected_provider not in runtime.BRIDGES:
            raise ReportError("Choose a supported expected geometry provider.")
        if allow_provider_change:
            raise ReportError("Choose an expected provider or a provider A/B comparison, not both.")
    baseline, candidate = summarize(baseline), summarize(candidate)
    reasons = [f"{name}: {reason}" for name, side in (("Baseline", baseline), ("Candidate", candidate))
               for reason in side["issues"]]
    for name, side in (("Baseline", baseline), ("Candidate", candidate)):
        if expected_profile is not None and side["settings"]["profile"] != expected_profile:
            reasons.append(f"{name}: recorded GPU profile does not match expected {expected_profile}.")
        if expected_provider is not None and side["settings"]["provider"] != expected_provider:
            reasons.append(f"{name}: recorded geometry provider does not match expected {expected_provider}.")
    provider_changed = False
    monitored = baseline["report_version"] == runtime.MONITOR_REPORT_VERSION
    same_version = baseline["report_version"] == candidate["report_version"]
    if baseline["diagnostic"] != candidate["diagnostic"]:
        reasons.append("Use two Performance tests or two ordinary rehearsals.")
    if not same_version:
        reasons.append("Report versions differ; export both runs with the same recorder.")
    elif require_monitor and not monitored:
        reasons.append("Show Monitor required: export two v3 rehearsals to verify look and geometry settings.")
    elif monitored:
        for key, label in WORKLOAD.items():
            if baseline["settings"][key] != candidate["settings"][key]:
                reasons.append(f"{label} differs between runs.")
    for key, label in zip(SETTINGS, SETTING_LABELS):
        a, b = (side["settings"][key] for side in (baseline, candidate))
        if a is not None and b is not None and a != b:
            if key == "provider":
                provider_changed = True
                if not allow_provider_change and expected_provider is None:
                    reasons.append("Geometry providers differ; explicitly select a provider A/B comparison.")
            else:
                reasons.append(f"{label} differs between runs.")
    a, b = sorted(side["elapsed_s"] for side in (baseline, candidate))
    if b and a / b < MIN_DURATION_RATIO:
        reasons.append("The shorter sampling window is less than 90% of the longer one.")
    recoveries = [side["recovery_seconds"] for side in (baseline, candidate)]
    if len(recoveries[0]) != len(recoveries[1]):
        reasons.append("The number of worker restart marks differs between runs.")

    deltas = {}
    if not reasons:
        for key in ("live_sample_pct", "stale_sample_pct"):
            deltas[key] = round(candidate[key] - baseline[key], 2)
        for _, metric, _ in TIMING_FIELDS + (MONITOR_FIELDS if monitored else ()):
            if all(side["timing_sample_counts"][metric] >= MIN_SAMPLES for side in (baseline, candidate)):
                deltas[metric] = round(candidate[metric] - baseline[metric], 3)
        if baseline["diagnostic"]:
            for _, metric, _ in performance.METRICS:
                if all(side["timing_sample_counts"][metric] >= max(
                        MIN_SAMPLES, side["sample_count"] * MIN_COVERAGE_PCT / 100)
                        for side in (baseline, candidate)):
                    deltas[metric] = round(candidate[metric] - baseline[metric], 3)
        if all(len(values) == 1 and values[0] is not None for values in recoveries):
            deltas["single_restart_recovery_s"] = round(recoveries[1][0] - recoveries[0][0], 3)

    return dict(version="flexgpu-rehearsal-comparison/v1", status="review_needed" if reasons else "comparable",
                comparison=None if reasons else ("provider_ab" if provider_changed else "same_provider"),
                expected_profile=expected_profile, expected_provider=expected_provider,
                require_monitor=require_monitor, baseline=baseline, candidate=candidate,
                reasons=reasons, deltas=deltas,
                limitations=LIMITATIONS + (("Legacy v2 lacks look, RGB/XYZ resolution and geometry settings.",)
                                           if not (monitored and same_version) else ()), live_visual_acceptance=False)


def _read(path):
    try:
        # Refuse shares, devices, directories and oversized input. Read only
        # the two files explicitly named by the operator; never echo full paths.
        if path.suffix.lower() != ".json" or str(path).startswith(("\\\\", "//")):
            raise ReportError("Select a local JSON report file.")
        path = path.resolve(strict=True)
        if str(path).startswith(("\\\\", "//")) or not path.is_file():
            raise ReportError("Select a local JSON report file.")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    except (OSError, RuntimeError):
        raise ReportError("Could not read the local report.") from None
    if len(data) > MAX_BYTES:
        raise ReportError("Report exceeds the 4 MiB input limit.")
    try:
        return json.loads(data)
    except (ValueError, RecursionError):
        raise ReportError("Report is not valid JSON.") from None


def _text(result):
    def cell(value):
        return "n/a" if value is None else f"{value:.2f}"

    a, b, deltas = result["baseline"], result["candidate"], result["deltas"]
    for label, side in (("Baseline", a), ("Candidate", b)):
        profile, provider, layout, size = (side["settings"][key] for key in SETTINGS)
        wall = f"{size[0]}x{size[1]}" if size is not None else "unknown"
        yield f"{label}: {profile or 'unknown'} / {provider or 'unknown'} / {layout or 'unknown'} / {wall}"
        if side["report_version"] == runtime.MONITOR_REPORT_VERSION:
            s = side["settings"]
            sizes = ["%dx%d" % s[k] if s[k] else "n/a" for k in ("source_size", "geometry_size")]
            yield (f"  RGB {sizes[0]} / XYZ {sizes[1]} / {s['capture_fps'] or 'n/a'} Hz / "
                   f"{s['point_budget'] or 'n/a'} points / {s['completion'] or 'n/a'} / "
                   f"look {(s['look_digest'] or 'n/a')[:10]}")
        yield (f"  {side['sample_count']} samples in {side['elapsed_s']:.2f} s "
               f"({side['coverage_pct']:.1f}% coverage)")
    yield f"\n{'Sampled metric':30} {'Baseline':>12} {'Candidate':>12} {'Change':>12}"
    metrics = TIMING_FIELDS + (MONITOR_FIELDS if any(side["report_version"] == runtime.MONITOR_REPORT_VERSION
                                                     for side in (a, b)) else ())
    if a["diagnostic"] or b["diagnostic"]:
        metrics += performance.METRICS
    for key, label in (("live_sample_pct", "Live samples (%)"),
                       ("stale_sample_pct", "Stale geometry samples (%)"),
                       *((metric, label) for _, metric, label in metrics)):
        delta = f"{deltas[key]:+.2f}" if key in deltas else "n/a"
        yield f"{label:30} {cell(a.get(key)):>12} {cell(b.get(key)):>12} {delta:>12}"
    if not result["reasons"] and any(metric not in deltas for _, metric, _ in metrics):
        yield f"A timing change requires at least {MIN_SAMPLES} measured values per metric in each run."
    if a["diagnostic"] or b["diagnostic"]:
        yield ("Performance changes also require 80% readings per metric. "
               "Thermal % counts known SW/HW slowdown samples, not continuous time.")
    for label, side in (("Baseline", a), ("Candidate", b)):
        values = side["recovery_seconds"]
        recovery = ", ".join("unobserved" if v is None else f"{v:.2f}s" for v in values)
        yield f"{label} marked restarts: {recovery or 'none'}"
    if "single_restart_recovery_s" in deltas:
        yield f"Observed recovery change: {deltas['single_restart_recovery_s']:+.2f}s"
    yield "\nComparable samples." if not result["reasons"] else "\nReview needed; changes suppressed:"
    yield from (f"- {reason}" for reason in result["reasons"])
    yield "Change is candidate minus baseline (percentage points for sample fractions)."
    yield from result["limitations"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    providers = parser.add_mutually_exclusive_group()
    providers.add_argument("--allow-provider-change", action="store_true")
    providers.add_argument("--expected-provider", choices=tuple(runtime.BRIDGES),
                           help="Require both reports to use this geometry provider.")
    parser.add_argument("--require-monitor", action="store_true",
                        help="Require two v3 reports with matching monitored workloads.")
    parser.add_argument("--expected-profile", choices=runtime.PROFILES,
                        help="Require both exports to have the recorded GPU profile.")
    parser.add_argument("--json", action="store_true", help="Print a metadata-only JSON summary to stdout.")
    args = parser.parse_args(argv)
    try:
        baseline, candidate = _read(args.baseline), _read(args.candidate)
        if args.baseline.samefile(args.candidate):
            raise ReportError("Choose two distinct rehearsal files.")
        result = compare(baseline, candidate, allow_provider_change=args.allow_provider_change,
                         expected_profile=args.expected_profile, expected_provider=args.expected_provider,
                         require_monitor=args.require_monitor)
    except (ReportError, OSError) as error:
        message = str(error) if isinstance(error, ReportError) else "Could not access both local reports."
        print(f"[FlexShow rehearsal comparison] {message}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        print("\n".join(_text(result)))
    return 0 if result["status"] == "comparable" else 1


if __name__ == "__main__":
    sys.exit(main())
