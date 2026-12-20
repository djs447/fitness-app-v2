import { APP_NAME } from "../config/brand";
import { SOCIAL_NETWORKS } from "../config/social-networks";
import { Brand } from "./brand";
import { BrandIcon } from "./brand-icon";

/** The footer on every page: the brand and the social networks, not yet linked. */
export function SiteFooter() {
  return (
    <footer className="bg-brand text-brand-foreground">
      <div className="mx-auto flex w-full max-w-6xl flex-col items-center gap-4 px-4 py-6 sm:flex-row sm:justify-between sm:px-6">
        <Brand />
        <ul aria-label="Social media" className="flex items-center gap-5">
          {SOCIAL_NETWORKS.map((network) => (
            <li key={network.name}>
              <span
                role="img"
                aria-label={network.name}
                className="text-brand-muted"
              >
                <BrandIcon icon={network.icon} className="size-5" />
              </span>
            </li>
          ))}
        </ul>
        <p className="text-sm text-brand-muted">
          © {new Date().getFullYear()} {APP_NAME}
        </p>
      </div>
    </footer>
  );
}
