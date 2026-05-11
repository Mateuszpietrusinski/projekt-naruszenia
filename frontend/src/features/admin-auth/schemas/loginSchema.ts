/**
 * Zod schema for the admin login form.
 *
 * Mirrors the backend `slice-auth` body validator (Scenario 11/12): email
 * required + valid format, password required + non-empty. The inferred
 * `LoginInput` type is the source of truth for `<LoginForm>`.
 *
 * Polish error messages so the UI does not need a copy-table lookup.
 */
import { z } from "zod";

export const loginSchema = z.object({
  email: z
    .string({ required_error: "Email jest wymagany." })
    .min(1, "Email jest wymagany.")
    .email("Nieprawidłowy format adresu email."),
  password: z
    .string({ required_error: "Hasło jest wymagane." })
    .min(1, "Hasło jest wymagane."),
});

/** RHF-compatible form input type. */
export type LoginInput = z.infer<typeof loginSchema>;
