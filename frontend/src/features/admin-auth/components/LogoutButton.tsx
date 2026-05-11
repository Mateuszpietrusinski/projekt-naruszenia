/**
 * "Wyloguj" button for the admin shell header.
 *
 * Calls `useAuth().logout()` (which revokes the server-side refresh token,
 * clears the in-memory access token and evicts the react-query cache),
 * then navigates to `/admin/login`. Keyboard reachable; renders a
 * `<Spinner>` while the network round-trip is in flight.
 */
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { Button } from "@/shared/ui/Button";

import { useAuth } from "../hooks/useAuth";

export function LogoutButton(): JSX.Element {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [isLoggingOut, setIsLoggingOut] = useState(false);

  async function handleClick(): Promise<void> {
    setIsLoggingOut(true);
    try {
      await logout();
    } finally {
      setIsLoggingOut(false);
      navigate("/admin/login", { replace: true });
    }
  }

  return (
    <Button
      variant="secondary"
      isLoading={isLoggingOut}
      onClick={handleClick}
      aria-label="Wyloguj z panelu administratora"
    >
      Wyloguj
    </Button>
  );
}
