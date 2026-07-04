# <Sequence> component

## What it does
Sequence lets you time a child component to only appear during a specific range of frames. Think of it like a video track in a timeline editor — you specify when it starts and how long it lasts.

## Import
```typescript
import { Sequence } from 'remotion';
```

## Key props
- `from` (number): The frame on which this sequence starts (relative to the parent composition)
- `durationInFrames` (number): How many frames this sequence lasts
- `name` (string, optional): A label shown in the Remotion Studio timeline

## Basic usage — multiple scenes in sequence
```typescript
import { Sequence } from 'remotion';

const MyComposition: React.FC = () => {
  return (
    <>
      {/* Scene 1: frames 0-89 (3 seconds at 30fps) */}
      <Sequence from={0} durationInFrames={90} name="Scene 1">
        <SceneOne />
      </Sequence>

      {/* Scene 2: frames 90-179 */}
      <Sequence from={90} durationInFrames={90} name="Scene 2">
        <SceneTwo />
      </Sequence>

      {/* Scene 3: frames 180-269 */}
      <Sequence from={180} durationInFrames={90} name="Scene 3">
        <SceneThree />
      </Sequence>
    </>
  );
};
```

## IMPORTANT: useCurrentFrame inside a Sequence
When useCurrentFrame() is called inside a <Sequence>, it returns the frame number RELATIVE to that Sequence's start — not the global frame. So frame 0 inside the second Sequence is global frame 90.

```typescript
// Inside <Sequence from={90} durationInFrames={90}>
const frame = useCurrentFrame(); // Returns 0 at global frame 90, 89 at global frame 179
```

## Common mistake
Overlapping Sequences are allowed (they stack on top of each other for transitions), but overlapping scenes without a clear z-index or opacity plan will cause visual confusion.
