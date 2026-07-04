# AbsoluteFill and staticFile

## AbsoluteFill

A convenience component that renders its children as a full-size,
absolutely-positioned div covering the entire composition frame.
Equivalent to writing a div with `position: absolute; top: 0; left: 0;
width: 100%; height: 100%`.

### Import
```typescript
import { AbsoluteFill } from 'remotion';
```

### Usage — full-frame image layer
```typescript
const Scene: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: '#000' }}>
    <img src={staticFile('images/photo.jpg')}
         style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
  </AbsoluteFill>
);
```

### Usage — stacking layers (image + caption overlay)
```typescript
const Scene: React.FC = () => (
  <AbsoluteFill>
    {/* Layer 1: background image */}
    <AbsoluteFill>
      <img src={staticFile('images/photo.jpg')}
           style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
    </AbsoluteFill>

    {/* Layer 2: caption overlay — renders on top */}
    <AbsoluteFill style={{
      justifyContent: 'flex-end',
      alignItems: 'center',
      paddingBottom: 80,
    }}>
      <div style={{ color: 'white', fontSize: 48 }}>Caption text</div>
    </AbsoluteFill>
  </AbsoluteFill>
);
```

### Common mistake
Forgetting `objectFit: 'cover'` on an image inside AbsoluteFill causes
the image to stretch or not fill the frame. Always set it.

---

## staticFile()

Returns the URL for a file in the Remotion project's `public/` folder.
This is the correct way to reference local images, fonts, and audio.

### Import
```typescript
import { staticFile } from 'remotion';
```

### Usage
```typescript
// Image in remotion/public/images/photo1.jpg
<img src={staticFile('images/photo1.jpg')} />

// Font in remotion/public/fonts/Inter.woff2
// (use in CSS @font-face or style attribute)
const fontUrl = staticFile('fonts/Inter.woff2');
```

### IMPORTANT: public/ folder location
Files referenced by staticFile() must be in the `public/` subfolder of
your Remotion project directory:

```
remotion/
├── public/
│   └── images/
│       ├── photo1.jpg   ← staticFile('images/photo1.jpg')
│       └── photo2.jpg   ← staticFile('images/photo2.jpg')
├── src/
│   └── Video.tsx
└── package.json
```

The FotoOwl pipeline copies images to `remotion/public/images/` before
rendering so staticFile() paths always resolve correctly.

### Common mistake
Using a raw file path like `/home/user/images/photo.jpg` instead of
staticFile(). This works in development but breaks when Remotion
bundles the project for server-side rendering. Always use staticFile().
