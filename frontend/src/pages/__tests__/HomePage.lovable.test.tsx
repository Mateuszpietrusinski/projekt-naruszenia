/**
 * Integration test for `<HomePage>` — port-lovable-frontend-ui.
 *
 * Asserts:
 *   - the seven canonical sections render in document order;
 *   - the breathing-orb element exists and is marked aria-hidden;
 *   - anchor-link targets (#samoocena, #po-wyslaniu, #jak-to-dziala, #faq)
 *     resolve to in-page section ids;
 *   - the skip-to-main link is the first focusable element and targets
 *     #tresc;
 *   - exactly one banner / main / contentinfo landmark renders.
 */
/* global HTMLElement */
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { HomePage } from "../HomePage";

function renderHomePage(): HTMLElement {
  const { container } = render(
    <MemoryRouter>
      <HomePage />
    </MemoryRouter>,
  );
  return container;
}

describe("<HomePage>", () => {
  it("renders the seven sections in document order", () => {
    const container = renderHomePage();
    const sections = container.querySelectorAll("main > section");
    expect(sections).toHaveLength(7);
    const dataSections = Array.from(sections).map((s) =>
      s.getAttribute("data-section"),
    );
    expect(dataSections).toEqual([
      "hero",
      "trust",
      "self-assessment",
      "after-submit",
      "how-it-works",
      "dpo-callout",
      "faq",
    ]);
  });

  it("renders the breathing-orb element marked aria-hidden", () => {
    const container = renderHomePage();
    const orb = container.querySelector(".orb-breathe");
    expect(orb).not.toBeNull();
    expect(orb?.getAttribute("aria-hidden")).toBe("true");
  });

  it("resolves the secondary CTA anchor target #samoocena", () => {
    const container = renderHomePage();
    const target = container.querySelector("#samoocena");
    expect(target).not.toBeNull();
    expect(target?.tagName.toLowerCase()).toBe("section");
  });

  it("resolves the #jak-to-dziala anchor target", () => {
    const container = renderHomePage();
    const target = container.querySelector("#jak-to-dziala");
    expect(target).not.toBeNull();
  });

  it("resolves the #faq anchor target", () => {
    const container = renderHomePage();
    const target = container.querySelector("#faq");
    expect(target).not.toBeNull();
  });

  it("resolves the #po-wyslaniu anchor target", () => {
    const container = renderHomePage();
    const target = container.querySelector("#po-wyslaniu");
    expect(target).not.toBeNull();
  });

  it("renders exactly one banner / main / contentinfo landmark", () => {
    renderHomePage();
    expect(screen.getAllByRole("banner")).toHaveLength(1);
    expect(screen.getAllByRole("main")).toHaveLength(1);
    expect(screen.getAllByRole("contentinfo")).toHaveLength(1);
  });

  it("main has id='tresc' so the skip link targets it", () => {
    renderHomePage();
    const main = screen.getByRole("main");
    expect(main.getAttribute("id")).toBe("tresc");
  });

  it("skip-to-main link is the first link in the document", () => {
    const container = renderHomePage();
    const firstLink = container.querySelector("a");
    expect(firstLink?.textContent).toContain("Przejdź do treści");
    expect(firstLink?.getAttribute("href")).toBe("#tresc");
  });

  it("does not render any Nowość announcement element", () => {
    renderHomePage();
    expect(screen.queryByText(/Nowość/)).not.toBeInTheDocument();
  });
});
