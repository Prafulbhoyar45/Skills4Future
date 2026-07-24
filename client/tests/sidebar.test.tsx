import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

// Sidebar uses both usePathname and useRouter (router.push on chat selection/creation).
const pushMock = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/chat",
  useRouter: () => ({ push: pushMock, replace: vi.fn(), prefetch: vi.fn(), back: vi.fn() }),
}));

import { Sidebar } from "@/components/layout/Sidebar";
import { useAuthStore, useUiStore } from "@/store";

describe("Sidebar (role-aware nav)", () => {
  beforeEach(() => { useUiStore.setState({ sidebarOpen: true }); useAuthStore.getState().clear(); });

  it("hides admin links for non-admins", () => {
    useAuthStore.setState({ user: { subject: "s", roles: ["student"] }, isAuthenticated: true });
    render(<Sidebar />);
    expect(screen.getByRole("link", { name: /Chat/ })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Administration/ })).toBeNull();
  });

  it("shows admin links for admins", () => {
    useAuthStore.setState({ user: { subject: "a", roles: ["administrator"] }, isAuthenticated: true });
    render(<Sidebar />);
    expect(screen.getByRole("link", { name: /Administration/ })).toBeInTheDocument();
  });
});
