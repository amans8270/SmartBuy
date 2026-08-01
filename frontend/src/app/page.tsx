import { redirect } from "next/navigation";

/**
 * The cinematic landing is intentionally gone — a daily-use tool should open
 * straight onto the work. Unauthenticated visitors are bounced to /login by
 * the (os) group's auth guard.
 */
export default function RootPage() {
  redirect("/dashboard");
}
