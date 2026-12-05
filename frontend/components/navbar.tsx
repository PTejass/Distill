"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { LogOut, Menu, Moon, Sun, User } from "lucide-react";
import { toast } from "sonner";

import { authApi, UserProfile } from "@/lib/api";
import { Button, buttonVariants } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";

export function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [isDark, setIsDark] = useState(false);

  useEffect(() => {
    const root = document.documentElement;
    const saved = localStorage.getItem("theme");
    const shouldBeDark =
      saved === "dark" ||
      (!saved && window.matchMedia("(prefers-color-scheme: dark)").matches);
    if (shouldBeDark) {
      root.classList.add("dark");
    } else if (saved === "light") {
      root.classList.add("light");
    }
    queueMicrotask(() => setIsDark(shouldBeDark));

    authApi
      .me()
      .then(setUser)
      .catch(() => {
        router.replace("/login");
      });

    function handleUserUpdated(event: Event) {
      const custom = event as CustomEvent<UserProfile>;
      if (custom.detail) {
        setUser(custom.detail);
      }
    }
    window.addEventListener("user-updated", handleUserUpdated);
    return () => window.removeEventListener("user-updated", handleUserUpdated);
  }, [router]);

  function toggleTheme() {
    const root = document.documentElement;
    const nextDark = !isDark;
    root.classList.remove("light", "dark");
    root.classList.add(nextDark ? "dark" : "light");
    localStorage.setItem("theme", nextDark ? "dark" : "light");
    setIsDark(nextDark);
  }

  async function handleLogout() {
    try {
      await authApi.logout();
    } catch {
      // Clear local route even if remote logout failed.
    }
    toast.success("Signed out");
    router.push("/login");
    router.refresh();
  }

  const navLinks = [
    { id: "nav-new-link", href: "/new", label: "New" },
    { id: "nav-history-link", href: "/history", label: "History" },
  ];

  return (
    <header id="main-navbar" className="border-b border-border bg-card">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-6">
          <Link
            href="/new"
            className="font-display text-lg font-semibold tracking-tight text-foreground"
          >
            Text Analyzer
          </Link>

          <nav aria-label="Main navigation" className="hidden items-center gap-1 md:flex">
            {navLinks.map((item) => {
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  id={item.id}
                  href={item.href}
                  className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                    active
                      ? "bg-secondary text-foreground"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="hidden items-center gap-2 md:flex">
          <Button
            id="theme-toggle-btn"
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
            className="h-10 w-10"
          >
            {isDark ? (
              <Sun className="h-4 w-4" strokeWidth={1.5} />
            ) : (
              <Moon className="h-4 w-4" strokeWidth={1.5} />
            )}
          </Button>

          <DropdownMenu>
            <DropdownMenuTrigger
              id="user-menu-btn"
              className={`${buttonVariants({ variant: "outline", size: "sm" })} h-10 gap-2`}
            >
              <User className="h-4 w-4" strokeWidth={1.5} />
              <span className="max-w-[180px] truncate text-sm">
                {user?.username || user?.email || "Account"}
              </span>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              <DropdownMenuGroup>
                <DropdownMenuLabel className="truncate font-normal text-xs text-muted-foreground">
                  {user?.email ?? "Signed in"}
                </DropdownMenuLabel>
              </DropdownMenuGroup>
              <DropdownMenuSeparator />
              <DropdownMenuItem
                id="menu-account-link"
                onClick={() => router.push("/account")}
                className="cursor-pointer"
              >
                <User className="mr-2 h-4 w-4" strokeWidth={1.5} />
                Account
              </DropdownMenuItem>
              <DropdownMenuItem id="logout-btn" onClick={handleLogout} className="cursor-pointer">
                <LogOut className="mr-2 h-4 w-4" strokeWidth={1.5} />
                Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        <div className="flex items-center gap-1 md:hidden">
          <Button
            id="mobile-theme-toggle-btn"
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
            className="h-11 w-11"
          >
            {isDark ? (
              <Sun className="h-4 w-4" strokeWidth={1.5} />
            ) : (
              <Moon className="h-4 w-4" strokeWidth={1.5} />
            )}
          </Button>

          <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
            <SheetTrigger
              id="mobile-nav-trigger"
              aria-label="Open navigation menu"
              className={`${buttonVariants({ variant: "ghost", size: "icon" })} h-11 w-11`}
            >
              <Menu className="h-5 w-5" strokeWidth={1.5} />
            </SheetTrigger>
            <SheetContent id="mobile-nav-sheet" side="right" className="w-72">
              <SheetHeader>
                <SheetTitle className="font-display text-left">Text Analyzer</SheetTitle>
              </SheetHeader>
              <div className="mt-6 flex flex-col gap-2">
                {navLinks.map((item) => (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className="flex min-h-11 items-center rounded-md px-3 text-sm font-medium text-foreground hover:bg-secondary"
                  >
                    {item.label}
                  </Link>
                ))}
                <div className="my-2 border-t border-border" />
                <p className="truncate px-3 text-xs text-muted-foreground">
                  {user?.username ? `${user.username} (${user.email})` : (user?.email ?? "Signed in")}
                </p>
                <Link
                  id="mobile-account-link"
                  href="/account"
                  onClick={() => setMobileOpen(false)}
                  className="flex min-h-11 items-center rounded-md px-3 text-sm font-medium text-foreground hover:bg-secondary"
                >
                  <User className="mr-2 h-4 w-4" strokeWidth={1.5} />
                  Account
                </Link>
                <Button
                  id="mobile-logout-btn"
                  variant="outline"
                  onClick={() => {
                    setMobileOpen(false);
                    handleLogout();
                  }}
                  className="mt-1 min-h-11 w-full justify-start"
                >
                  <LogOut className="mr-2 h-4 w-4" strokeWidth={1.5} />
                  Sign out
                </Button>
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </header>
  );
}
