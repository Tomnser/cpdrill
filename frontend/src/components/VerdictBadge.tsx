import type { Verdict } from "../api/client";
import { VERDICT_LABEL } from "../lib/format";

export function VerdictBadge({ verdict, long = false }: { verdict: Verdict; long?: boolean }) {
  return (
    <span className={`verdict verdict-${verdict}`} title={VERDICT_LABEL[verdict]}>
      {long ? VERDICT_LABEL[verdict] : verdict}
    </span>
  );
}
