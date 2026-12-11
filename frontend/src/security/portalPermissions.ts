
type PortalUser = {
  role: string;
  active: boolean;
} | null | undefined;

const doctorPaths = new Set([
  "/",
  "/assistant",
  "/cases",
  "/documents",
  "/evidence",
  "/history",
  "/profile"
]);

const researcherPaths = new Set([
  "/",
  "/research",
  "/research-lab",
  "/evaluation",
  "/performance",
  "/analytics",
  "/reports"
]);

export function canAccessPortalPath(
  user: PortalUser,
  path: string
): boolean {

  if (!user?.active) {
    return false;
  }

  const normalized =
    path.replace(/\/+$/, "") || "/";

  if (user.role === "administrator") {

    const clinicalOnlyPaths = new Set([
      "/assistant",
      "/cases"
    ]);

    return !clinicalOnlyPaths.has(normalized);

  }

  if (user.role === "doctor") {
    return doctorPaths.has(normalized);
  }

  if (user.role === "researcher") {
    return researcherPaths.has(normalized);
  }

  return false;
}
