import {
  faFacebook,
  faInstagram,
  faLinkedin,
  faXTwitter,
  type IconDefinition,
} from "@fortawesome/free-brands-svg-icons";

/**
 * The social networks the footer shows. Not links yet: add each account's URL
 * here once it exists, and have the footer render links.
 */
export const SOCIAL_NETWORKS: readonly SocialNetwork[] = [
  { name: "Facebook", icon: faFacebook },
  { name: "X", icon: faXTwitter },
  { name: "Instagram", icon: faInstagram },
  { name: "LinkedIn", icon: faLinkedin },
];

interface SocialNetwork {
  name: string;
  icon: IconDefinition;
}
