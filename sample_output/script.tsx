import React from 'react';
import {
  Composition,
  Sequence,
  AbsoluteFill,
  staticFile,
  useCurrentFrame,
  registerRoot,
  interpolate,
} from 'remotion';

// Storyboard data
const storyboard = {
  "title": "A Sacred Union",
  "total_duration_frames": 1350,
  "scenes": [
    {
      "scene_number": 1,
      "image_filename": "AHD_6008.jpg",
      "duration_frames": 150,
      "caption": "the quiet anticipation",
      "transition_in": "dissolve",
      "animation": "zoom_in",
      "mood_note": "Establish a reflective, elegant tone. Focus on the bride's inner peace before the ceremony."
    },
    {
      "scene_number": 2,
      "image_filename": "AHD_6020.jpg",
      "duration_frames": 150,
      "caption": "a tender beginning",
      "transition_in": "dissolve",
      "animation": "zoom_in",
      "mood_note": "Introduce the couple and their first intimate ceremonial act."
    },
    {
      "scene_number": 3,
      "image_filename": "AHD_6024.jpg",
      "duration_frames": 120,
      "caption": "sacred vows",
      "transition_in": "dissolve",
      "animation": "pan_left",
      "mood_note": "A slightly different angle of the necklace ritual, emphasizing the detail and intimacy."
    },
    {
      "scene_number": 4,
      "image_filename": "AHD_6052.jpg",
      "duration_frames": 120,
      "caption": "moments of grace",
      "transition_in": "dissolve",
      "animation": "zoom_in",
      "mood_note": "Show the couple's natural affection and comfort with each other."
    },
    {
      "scene_number": 5,
      "image_filename": "AHD_6065.jpg",
      "duration_frames": 120,
      "caption": "their journey unfolds",
      "transition_in": "dissolve",
      "animation": "pan_right",
      "mood_note": "Continue the theme of intimacy and gentle care between the couple."
    },
    {
      "scene_number": 6,
      "image_filename": "AHD_6076.jpg",
      "duration_frames": 150,
      "caption": "hearts intertwined",
      "transition_in": "dissolve",
      "animation": "zoom_in",
      "mood_note": "A more settled, profound moment of connection between the couple."
    },
    {
      "scene_number": 7,
      "image_filename": "AHD_6106.jpg",
      "duration_frames": 150,
      "caption": "generations of love",
      "transition_in": "dissolve",
      "animation": "zoom_in",
      "mood_note": "Broaden the scope to include traditional family rituals, adding cultural depth."
    },
    {
      "scene_number": 8,
      "image_filename": "AHD_6142.jpg",
      "duration_frames": 120,
      "caption": "a loving embrace",
      "transition_in": "dissolve",
      "animation": "pan_left",
      "mood_note": "Show the community and family support around the couple."
    },
    {
      "scene_number": 9,
      "image_filename": "AHD_6148.jpg",
      "duration_frames": 120,
      "caption": "celebrating their union",
      "transition_in": "dissolve",
      "animation": "zoom_in",
      "mood_note": "A wider shot of the couple within the ceremonial setting, showing shared joy."
    },
    {
      "scene_number": 10,
      "image_filename": "AHD_6157.jpg",
      "duration_frames": 150,
      "caption": "forever begins here",
      "transition_in": "dissolve",
      "animation": "zoom_in",
      "mood_note": "A final shot of the couple, settled and content, signifying the completion of the ceremony and the start of their life together."
    }
  ],
  "narrative_arc": "A cinematic journey through the tender moments and sacred traditions of a wedding, culminating in the serene union of two souls."
};

// Constants for animation values
const DISSOLVE_DURATION_FRAMES = 30; // 1 second at 30fps
const CAPTION_ANIMATION_DURATION_FRAMES = 20; // ~0.66 seconds
const CAPTION_INITIAL_TRANSLATE_Y = 20; // Pixels
const ZOOM_AMOUNT = 0.06; // Scale from 1.0 to 1.06
const PAN_AMOUNT_PERCENT = 10; // Translate by 10% of width/height

type AnimationType = 'zoom_in' | 'pan_left' | 'pan_right';

interface SceneProps {
  imageFilename: string;
  caption: string;
  durationInFrames: number;
  animationType: AnimationType;
}

const Scene: React.FC<SceneProps> = ({
  imageFilename,
  caption,
  durationInFrames,
  animationType,
}) => {
  const frame = useCurrentFrame();

  // Scene-wide dissolve in
  const sceneOpacity = interpolate(frame, [0, DISSOLVE_DURATION_FRAMES], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  // Image animation (Ken Burns effect)
  let imageTransformStyle: React.CSSProperties = {};
  if (animationType === 'zoom_in') {
    const scale = interpolate(frame, [0, durationInFrames], [1.0, 1.0 + ZOOM_AMOUNT], {
      extrapolateRight: 'clamp',
    });
    imageTransformStyle = { transform: `scale(${scale})` };
  } else if (animationType === 'pan_left') {
    const translateX = interpolate(frame, [0, durationInFrames], [0, -PAN_AMOUNT_PERCENT], {
      extrapolateRight: 'clamp',
    });
    imageTransformStyle = { transform: `translateX(${translateX}%)` };
  } else if (animationType === 'pan_right') {
    const translateX = interpolate(frame, [0, durationInFrames], [0, PAN_AMOUNT_PERCENT], {
      extrapolateRight: 'clamp',
    });
    imageTransformStyle = { transform: `translateX(${translateX}%)` };
  }

  // Caption fade-in and slide-up animation
  const captionOpacity = interpolate(
    frame,
    [0, CAPTION_ANIMATION_DURATION_FRAMES],
    [0, 1],
    { extrapolateRight: 'clamp' }
  );

  const captionTranslateY = interpolate(
    frame,
    [0, CAPTION_ANIMATION_DURATION_FRAMES],
    [CAPTION_INITIAL_TRANSLATE_Y, 0],
    { extrapolateRight: 'clamp' }
  );

  return (
    <AbsoluteFill style={{ opacity: sceneOpacity }}>
      {/* Background Image Layer */}
      <AbsoluteFill style={imageTransformStyle}>
        <img
          src={staticFile(`images/${imageFilename}`)}
          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
          alt={caption}
        />
      </AbsoluteFill>

      {/* Caption Overlay Layer */}
      <AbsoluteFill
        style={{
          justifyContent: 'flex-end',
          alignItems: 'center',
          paddingBottom: 80,
          opacity: captionOpacity,
          transform: `translateY(${captionTranslateY}px)`,
        }}
      >
        <div
          style={{
            color: 'white',
            fontSize: 48,
            fontFamily: 'sans-serif', // Using a generic sans-serif font
            fontWeight: 'bold',
            textShadow: '2px 2px 4px rgba(0,0,0,0.7)',
            textAlign: 'center',
            maxWidth: '80%',
            lineHeight: 1.2,
          }}
        >
          {caption}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const FotoOwlVideo: React.FC = () => {
  let currentFromFrame = 0;

  return (
    <>
      {storyboard.scenes.map((scene) => {
        const from = currentFromFrame;
        currentFromFrame += scene.duration_frames;

        return (
          <Sequence
            key={scene.scene_number}
            from={from}
            durationInFrames={scene.duration_frames}
            name={`Scene ${scene.scene_number}: ${scene.caption}`}
          >
            <Scene
              imageFilename={scene.image_filename}
              caption={scene.caption}
              durationInFrames={scene.duration_frames}
              animationType={scene.animation as AnimationType}
            />
          </Sequence>
        );
      })}
    </>
  );
};

registerRoot(() => (
  <Composition
    id="FotoOwlVideo"
    component={FotoOwlVideo}
    durationInFrames={storyboard.total_duration_frames}
    fps={30}
    width={1920}
    height={1080}
  />
));