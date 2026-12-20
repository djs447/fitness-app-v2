import { Brand } from "@/shared/components/brand";

/** The header for visitors: the brand alone. */
export function PublicHeader() {
  return (
    <header className="bg-brand text-brand-foreground">
      <div className="mx-auto flex h-16 w-full max-w-6xl items-center px-4 sm:px-6">
        <Brand />
      </div>
    </header>
  );
}
