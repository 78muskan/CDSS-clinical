
type PortalUser = {
  role: string;
  active: boolean;
} | null | undefined;

const doctorPaths = new Set([
  "/",
  "/assistant",
  "/documents"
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
    return true;
  }

  if (user.role === "doctor") {
    return doctorPaths.has(normalized);
  }

  if (user.role === "researcher") {
    return researcherPaths.has(normalized);
  }

  return false;
}
