/* global Event, CustomEvent, navigator */
/**
 * Vitest suite for the `CopyPublicIdButton` component.
 *
 * Asserts that activating the button calls `navigator.clipboard.writeText`
 * with the exact `public_id` value AND emits an `incident-form:announce`
 * custom event whose Polish message confirms the copy. The page-level live
 * region is exercised here too — a tiny listener mirrors the event into
 * the DOM so the test can assert "Numer zgłoszenia skopiowany" appears.
 */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useEffect, useState } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  ANNOUNCE_EVENT,
  COPY_SUCCESS_TEXT,
  CopyPublicIdButton,
  type AnnounceEventDetail,
} from "../components/CopyPublicIdButton";

/**
 * Tiny harness mirroring announcement events into a live region — mirrors
 * what `IncidentFormPage` does in production.
 */
function Harness({ value }: { value: string }): JSX.Element {
  const [message, setMessage] = useState("");
  useEffect(() => {
    function handler(event: Event): void {
      const detail = (event as CustomEvent<AnnounceEventDetail>).detail;
      setMessage(detail?.message ?? "");
    }
    window.addEventListener(ANNOUNCE_EVENT, handler);
    return () => {
      window.removeEventListener(ANNOUNCE_EVENT, handler);
    };
  }, []);
  return (
    <div>
      <CopyPublicIdButton value={value} />
      <output role="status" aria-live="polite">
        {message}
      </output>
    </div>
  );
}

describe("CopyPublicIdButton", () => {
  let writeText: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    writeText = vi.fn().mockResolvedValue(undefined);
    // jsdom 25 exposes navigator.clipboard via a property descriptor that
    // resets to its real Clipboard instance on access, so plain
    // `Object.defineProperty` / direct assignment is overwritten. Wrap the
    // navigator in a Proxy and stub the global so navigator.clipboard
    // resolves to our spy at click time.
    const stubbedNavigator = new Proxy(navigator, {
      get(target, prop) {
        if (prop === "clipboard") {
          return { writeText };
        }
        const value = Reflect.get(target, prop);
        return typeof value === "function" ? value.bind(target) : value;
      },
    });
    vi.stubGlobal("navigator", stubbedNavigator);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("writes the public_id to the clipboard on click", async () => {
    const user = userEvent.setup();
    render(<Harness value="AHE-2026-042" />);
    await user.click(screen.getByRole("button", { name: /Skopiuj numer zgłoszenia/iu }));
    await waitFor(() => {
      expect(writeText).toHaveBeenCalledWith("AHE-2026-042");
    });
  });

  it("announces success in the live region", async () => {
    const user = userEvent.setup();
    render(<Harness value="AHE-2026-042" />);
    await user.click(screen.getByRole("button", { name: /Skopiuj numer zgłoszenia/iu }));
    const liveRegion = await screen.findByRole("status");
    expect(liveRegion).toHaveTextContent(COPY_SUCCESS_TEXT);
  });
});
