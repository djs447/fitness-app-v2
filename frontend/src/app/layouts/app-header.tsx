import {
  CircleUser,
  LogOut,
  Menu,
  NotebookPen,
  Plus,
  Settings,
  Upload,
} from "lucide-react";
import { Link, NavLink } from "react-router";

import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { useSignOut } from "@/features/auth/hooks/use-sign-out";
import { NotificationsBell } from "@/features/interactions/components/notifications-bell";
import { FollowersMenu } from "@/features/social/components/followers-menu";
import { Brand } from "@/shared/components/brand";
import { cn } from "@/shared/lib/utils";

import { NAV_ITEMS } from "./nav-items";

/**
 * The header for signed-in Users: the tabs, the Add Workout menu, the
 * Followers menu while Follow Requests wait, the Notifications bell, and an
 * account menu with
 * Settings and Sign out.
 * Below the small breakpoint the tabs move into a side menu.
 */
export function AppHeader() {
  return (
    <header className="bg-brand text-brand-foreground">
      <div className="mx-auto flex h-16 w-full max-w-6xl items-center gap-6 px-4 sm:px-6">
        <MobileNav />
        <Link
          to="/"
          className="rounded-md focus-visible:ring-2 focus-visible:ring-brand-accent focus-visible:outline-none"
        >
          <Brand />
        </Link>
        <nav aria-label="Main" className="hidden h-full sm:block">
          <ul className="flex h-full items-stretch gap-1">
            {NAV_ITEMS.map((item) => (
              <li key={item.to} className="flex">
                <NavLink
                  to={item.to}
                  end
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-2 border-b-4 px-3 pt-1 text-sm font-medium transition-colors hover:bg-brand-hover focus-visible:ring-2 focus-visible:ring-brand-accent focus-visible:outline-none focus-visible:ring-inset",
                      isActive ? "border-brand-accent" : "border-transparent",
                    )
                  }
                >
                  <item.icon aria-hidden="true" className="size-4" />
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <AddWorkoutMenu />
          <FollowersMenu />
          <NotificationsBell />
          <AccountMenu />
        </div>
      </div>
    </header>
  );
}

/**
 * The "+" menu for adding a Workout (FR-FEED-001): FIT Upload or Manual Entry.
 */
function AddWorkoutMenu() {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Add Workout"
          className="text-brand-foreground hover:bg-brand-hover hover:text-brand-foreground focus-visible:ring-brand-accent"
        >
          <Plus aria-hidden="true" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuLabel>Add Workout</DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem asChild>
          <Link to="/workouts/upload">
            <Upload aria-hidden="true" />
            Upload .FIT file
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild>
          <Link to="/workouts/new">
            <NotebookPen aria-hidden="true" />
            Enter manually
          </Link>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function AccountMenu() {
  const { data: currentUser } = useCurrentUser();
  const signOut = useSignOut();
  if (!currentUser) return null;

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          aria-label={`Account: ${currentUser.username}`}
          className="text-brand-foreground hover:bg-brand-hover hover:text-brand-foreground focus-visible:ring-brand-accent"
        >
          <CircleUser aria-hidden="true" />
          <span className="max-w-40 truncate">{currentUser.username}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuLabel className="truncate">
          Signed in as {currentUser.username}
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem asChild>
          <Link to="/settings">
            <Settings aria-hidden="true" />
            Settings
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem
          disabled={signOut.isPending}
          onSelect={() => {
            signOut.mutate();
          }}
        >
          <LogOut aria-hidden="true" />
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function MobileNav() {
  return (
    <Sheet>
      <SheetTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Open menu"
          className="text-brand-foreground hover:bg-brand-hover hover:text-brand-foreground focus-visible:ring-brand-accent sm:hidden"
        >
          <Menu aria-hidden="true" />
        </Button>
      </SheetTrigger>
      <SheetContent side="left" className="w-72">
        <SheetHeader>
          <SheetTitle>Menu</SheetTitle>
          <SheetDescription className="sr-only">
            Go to another part of the app.
          </SheetDescription>
        </SheetHeader>
        <nav aria-label="Main">
          <ul className="flex flex-col gap-1 px-4">
            {NAV_ITEMS.map((item) => (
              <li key={item.to}>
                <SheetClose asChild>
                  <NavLink
                    to={item.to}
                    end
                    className={({ isActive }) =>
                      cn(
                        "flex items-center gap-3 rounded-md px-3 py-2 font-medium hover:bg-accent",
                        isActive && "bg-accent",
                      )
                    }
                  >
                    <item.icon aria-hidden="true" className="size-4" />
                    {item.label}
                  </NavLink>
                </SheetClose>
              </li>
            ))}
          </ul>
        </nav>
      </SheetContent>
    </Sheet>
  );
}
