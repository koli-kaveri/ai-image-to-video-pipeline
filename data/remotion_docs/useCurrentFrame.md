# useCurrentFrame()

## What it does
Returns the current frame number (0-indexed integer). This is the core hook for any animation in Remotion. Every time Remotion renders a frame, this hook returns the frame number for that moment.

## Import
```typescript
import { useCurrentFrame } from 'remotion';
```

## Basic usage
```typescript
const MyScene: React.FC = () => {
  const frame = useCurrentFrame();
  const opacity = frame / 30; // 0 → 1 over the first 30 frames (1 second at 30fps)
  return <div style={{ opacity }}>Hello</div>;
};
```

## With interpolate() for smooth animation
```typescript
import { useCurrentFrame, interpolate } from 'remotion';

const MyScene: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Fade in over first 20 frames, stay at 1 for the rest
  const opacity = interpolate(frame, [0, 20], [0, 1], {
    extrapolateRight: 'clamp', // stops at 1, does not keep going
  });
  
  // Zoom: scale from 1.0 to 1.05 over entire duration
  const scale = interpolate(frame, [0, 90], [1.0, 1.05], {
    extrapolateRight: 'clamp',
  });
  
  return (
    <div style={{
      opacity,
      transform: `scale(${scale})`,
    }}>
      Content here
    </div>
  );
};
```

## Common mistake
Do NOT use useCurrentFrame() outside of a Remotion component tree. It will throw an error. Always use it inside a component that is registered with Remotion's composition system.
