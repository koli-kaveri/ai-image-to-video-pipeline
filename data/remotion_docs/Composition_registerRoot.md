# Composition and registerRoot

## What they do
Every Remotion project needs a root file that registers your compositions with Remotion's system. `registerRoot()` is the entry point. `<Composition>` is how you define a video's dimensions, FPS, and total duration.

## Import
```typescript
import { Composition, registerRoot } from 'remotion';
```

## Complete working root file pattern
```typescript
// src/index.ts  (the Remotion entry point)
import { registerRoot } from 'remotion';
import { Root } from './Root';

registerRoot(Root);
```

```typescript
// src/Root.tsx
import React from 'react';
import { Composition } from 'remotion';
import { MyVideo } from './MyVideo';

export const Root: React.FC = () => {
  return (
    <Composition
      id="MyVideo"           // Must be unique, used for CLI render command
      component={MyVideo}   // The React component that defines the video
      durationInFrames={300} // Total length: 300 frames / 30fps = 10 seconds
      fps={30}               // Frames per second
      width={1920}           // Video width in pixels
      height={1080}          // Video height in pixels
    />
  );
};
```

## The render CLI command
```bash
npx remotion render src/index.ts MyVideo --output output.mp4
#                    ↑ entry point  ↑ composition id   ↑ output file
```

## IMPORTANT: durationInFrames must match the sum of your Sequences
If your Composition has durationInFrames={300} but your sequences only cover 200 frames, the last 100 frames will be blank. Calculate total duration as the sum of all scene durationInFrames values.

## Common mistake
Forgetting `registerRoot()` causes the Remotion CLI to fail with "No compositions found". Always call it in the entry point file.
