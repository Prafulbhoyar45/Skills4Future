import { formatConfidence } from "@/lib/format";
import { Badge, Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui";

/** Renders the confidence returned by the API. The frontend NEVER computes confidence. */
export function ConfidenceIndicator({ confidence, abstained }: { confidence: number | null; abstained: boolean }) {
  if (confidence == null) return null;
  const variant = abstained ? "warning" : confidence >= 0.7 ? "success" : "secondary";
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Badge variant={variant} aria-label={`Confidence ${formatConfidence(confidence)}`}>
          {abstained ? "Abstained" : `Confidence ${formatConfidence(confidence)}`}
        </Badge>
      </TooltipTrigger>
      <TooltipContent>Grounded-or-abstain: value provided by the backend, not computed here.</TooltipContent>
    </Tooltip>
  );
}
