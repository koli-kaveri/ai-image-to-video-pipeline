# interpolate() and spring()

## interpolate()

Maps an input range to an output range with optional easing. The most-used utility in Remotion for smooth animations.

### Import
```typescript
import { interpolate } from 'remotion';
```

### Signature
```typescript
interpolate(
  value: number,        // current input value (usually useCurrentFrame())
  inputRange: number[], // [inputMin, inputMax]
  outputRange: number[],// [outputMin, outputMax]
  options?: {
    extrapolateLeft?: 'clamp' | 'extend' | 'identity';
    extrapolateRight?: 'clamp' | 'extend' | 'identity';
    easing?: (t: number) => number; // custom easing function
  }
): number
```

### Common patterns
```typescript
// Fade in over 20 frames, hold at 1.0
const opacity = interpolate(frame, [0, 20], [0, 1], {
  extrapolateRight: 'clamp',
});

// Fade out in last 20 frames of a 90-frame scene
const opacity = interpolate(frame, [70, 90], [1, 0], {
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
});

// Ken Burns slow zoom (scale 1.0 → 1.06 over full 90 frames)
const scale = interpolate(frame, [0, 90], [1.0, 1.06], {
  extrapolateRight: 'clamp',
});

// Caption slide up (translateY 20px → 0 over first 15 frames)
const translateY = interpolate(frame, [0, 15], [20, 0], {
  extrapolateRight: 'clamp',
});
```

### extrapolateRight: 'clamp'
This is almost always what you want. Without it, the interpolation continues past outputMax linearly — opacity would go beyond 1.0, scale would go beyond your intended maximum. Always add 'clamp' unless you explicitly want extrapolation.

---

## spring()

Creates a physically-based spring animation. Good for bouncy, natural-feeling motion. Less common than interpolate but useful for UI-like elements.

### Import
```typescript
import { spring, useVideoConfig } from 'remotion';
```

### Basic usage
```typescript
const { fps } = useVideoConfig();
const progress = spring({
  fps,
  frame,
  config: {
    damping: 80,    // Higher = less bouncy
    stiffness: 200, // Higher = faster spring
    mass: 0.5,      // Higher = heavier, slower
  },
});
// progress goes from 0 to 1 with a spring curve
```

### Common mistake
spring() is heavier to compute than interpolate(). For simple linear or ease animations, prefer interpolate() with a custom easing function.
