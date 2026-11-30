import {registerRoot, Composition, AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import React from 'react';
const Hello: React.FC = () => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{background:'#111',justifyContent:'center',alignItems:'center'}}>
    <h1 style={{color:'white',fontSize:90,opacity:interpolate(f,[0,30],[0,1])}}>Remotion OK</h1>
  </AbsoluteFill>;
};
const Root = () => <Composition id="Hello" component={Hello} durationInFrames={60} fps={30} width={1080} height={1080}/>;
registerRoot(Root);
