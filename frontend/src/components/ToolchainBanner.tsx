import { useToolchain } from "../api/queries";

/** Compilers in use (top right) and any toolchain warnings (full-width bar). */
export function ToolchainBanner() {
  const { data, error } = useToolchain();
  if (error) return <div className="toolchain toolchain-warning">Backend unreachable: {error.message}</div>;
  const cpp = data?.find((t) => t.language === "cpp");
  if (!cpp) return null;
  const warnings = data?.flatMap((t) => (t.available ? t.warnings : [])) ?? [];
  return (
    <>
      <div className="toolchain" title={`debug runs: ${cpp.debug.compiler ?? "unavailable"}`}>
        {cpp.display_name}: {cpp.release.compiler ?? "no compiler"}
      </div>
      {warnings.length > 0 && (
        <div className="toolchain-warnings">
          {warnings.map((w) => (
            <div key={w}>⚠ {w}</div>
          ))}
        </div>
      )}
    </>
  );
}
