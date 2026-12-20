import { Link } from "react-router";

import { Button } from "@/components/ui/button";

/** An empty list's message, with a link to enter a Workout. */
export function EnterWorkoutPrompt({ message }: EnterWorkoutPromptProps) {
  return (
    <div className="flex flex-col items-start gap-3 rounded-xl border p-6">
      <p>{message}</p>
      <Button asChild>
        <Link to="/workouts/new">Enter a Workout</Link>
      </Button>
    </div>
  );
}

interface EnterWorkoutPromptProps {
  message: string;
}
