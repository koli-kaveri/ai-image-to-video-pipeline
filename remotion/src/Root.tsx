import React from "react";
import { Composition } from "remotion";
import { FotoOwlVideo } from "./Video";

export const Root: React.FC = () => {
  return (
    <Composition
      id="FotoOwlVideo"
      component={FotoOwlVideo}
      durationInFrames={1350}
      fps={30}
      width={1920}
      height={1080}
    />
  );
};
