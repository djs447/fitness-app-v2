import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import type { components } from "@/api/schema";

/** Who can see a Workout: Everyone, Followers or Only Me (FR-SOC-006). */
export function VisibilityField({ id, value, onChange }: VisibilityFieldProps) {
  return (
    <div className="flex flex-col gap-3">
      <span id={`${id}-visibility`} className="text-sm font-medium">
        Visibility
      </span>
      <RadioGroup
        aria-labelledby={`${id}-visibility`}
        value={value}
        onValueChange={(chosen) => {
          const option = VISIBILITY_OPTIONS.find((o) => o.value === chosen);
          if (option) onChange(option.value);
        }}
        className="flex flex-col gap-3"
      >
        {VISIBILITY_OPTIONS.map((option) => (
          <div key={option.value} className="flex items-start gap-3">
            <RadioGroupItem
              id={`${id}-visibility-${option.value}`}
              value={option.value}
              aria-describedby={`${id}-visibility-${option.value}-hint`}
              className="mt-0.5"
            />
            <div className="flex flex-col gap-1">
              <Label htmlFor={`${id}-visibility-${option.value}`}>
                {option.label}
              </Label>
              <span
                id={`${id}-visibility-${option.value}-hint`}
                className="text-sm text-muted-foreground"
              >
                {option.hint}
              </span>
            </div>
          </div>
        ))}
      </RadioGroup>
    </div>
  );
}

const VISIBILITY_OPTIONS: readonly {
  value: Visibility;
  label: string;
  hint: string;
}[] = [
  {
    value: "everyone",
    label: "Everyone",
    hint: "Any signed-in User can see it.",
  },
  {
    value: "followers",
    label: "Followers",
    hint: "Only you and your Followers can see it.",
  },
  { value: "only_me", label: "Only Me", hint: "Only you can see it." },
];

export type Visibility = components["schemas"]["VisibilityEnum"];

interface VisibilityFieldProps {
  id: string;
  value: Visibility;
  onChange: (value: Visibility) => void;
}
