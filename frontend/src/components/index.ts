/**
 * Design System Components
 *
 * Re-exports all shared UI components for the IdeaValidator app.
 */

// Layout
export { Layout } from "./Layout";
export type { LayoutVariant } from "./Layout";

// Card
export { Card, CardHeader } from "./Card";
export type { CardVariant } from "./Card";

// Typography
export { Heading, Text, Badge } from "./Typography";

// Button
export { Button } from "./Button";

// IdeaScoreCard (Circular progress bar for report dashboard)
export { IdeaScoreCard } from "./IdeaScoreCard";

// PainPointsCard (Pain points bullet list for report dashboard)
export { PainPointsCard } from "./PainPointsCard";

// OpportunitiesCard (Green-accented opportunities list for report dashboard)
export { OpportunitiesCard } from "./OpportunitiesCard";

// CompetitorOpportunityCard (Gradient accent card for competitor section)
export { CompetitorOpportunityCard } from "./CompetitorOpportunityCard";

// CompetitorCard (Individual competitor card with strengths/weaknesses)
export { CompetitorCard } from "./CompetitorCard";

// MarketSizeCards (TAM/SAM/SOM cards for report dashboard)
export { MarketSizeCards } from "./MarketSizeCards";

// MarketDetailCards (CAGR + Market Stage cards below TAM/SAM/SOM)
export { MarketDetailCards } from "./MarketDetailCards";

// RisksCard (Warning-styled risks list for report dashboard)
export { RisksCard } from "./RisksCard";

// StartupWisdomCard (AI joke/metaphor at bottom of report dashboard)
export { StartupWisdomCard } from "./StartupWisdomCard";

// SubcategoryScoreBars (Horizontal score bars for report dashboard)
export { SubcategoryScoreBars } from "./SubcategoryScoreBars";

// DiscussionsCard (Reddit/HN discussion items for report dashboard)
export { DiscussionsCard } from "./DiscussionsCard";

// AgentCard (Research agent status card for Screen 3)
export { AgentCard } from "./AgentCard";
export type { AgentAccent, AgentCardProps } from "./AgentCard";
