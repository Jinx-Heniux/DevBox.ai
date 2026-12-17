// The Home page's "How it works" steps follow the milestone the portal has reached (FR-21).
// Raise CURRENT_MILESTONE in the change that completes a milestone.

export const CURRENT_MILESTONE = 0;

export type StepStatus = 'Available now' | 'Planned';

export interface HomeStep {
  number: 1 | 2 | 3;
  title: string;
  body: string;
  status: StepStatus;
}

const STEP_3_WITH_CLOUD =
  'Download a bundle for your own machine, or deploy to your own cloud account. You keep full control.';
const STEP_3_BUNDLE_ONLY =
  'Download a bundle and run it on your own machine. Deploying to your own cloud account is planned. You keep full control.';

/** Copy and statuses from SPEC.md §6.4 and FR-21. */
export function homeSteps(milestone: number = CURRENT_MILESTONE): HomeStep[] {
  return [
    {
      number: 1,
      title: 'Find an app',
      body: 'Search the catalog and read what each app does, its licence and where its source code lives.',
      status: 'Available now',
    },
    {
      number: 2,
      title: 'Try a demo',
      body: 'Start a short-lived demo of the app before you install anything.',
      status: milestone >= 2 ? 'Available now' : 'Planned',
    },
    {
      number: 3,
      title: 'Run your own copy',
      body: milestone >= 1 && milestone < 3 ? STEP_3_BUNDLE_ONLY : STEP_3_WITH_CLOUD,
      status: milestone >= 1 ? 'Available now' : 'Planned',
    },
  ];
}
