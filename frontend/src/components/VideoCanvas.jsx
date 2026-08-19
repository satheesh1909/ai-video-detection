import { useEffect, useRef } from "react";
import { useApp } from "../context/AppContext";

// Bounding boxes and labels are drawn server-side (backend/utils.py) before
// the frame is JPEG-encoded, so this component only needs to paint the
// image — no duplicate client-side box drawing.
export default function VideoCanvas() {
  const canvasRef = useRef(null);
  const imgRef = useRef(new Image());
  const { currentFrame, cameraActive, mirrorVideo, feedConnected } = useApp();

  useEffect(() => {
    if (!currentFrame) return;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    const img = imgRef.current;

    img.onload = () => {
      if (canvas.width !== img.width || canvas.height !== img.height) {
        canvas.width = img.width;
        canvas.height = img.height;
      }
      ctx.save();
      if (mirrorVideo) {
        ctx.translate(canvas.width, 0);
        ctx.scale(-1, 1);
      }
      ctx.drawImage(img, 0, 0);
      ctx.restore();
    };
    img.src = `data:image/jpeg;base64,${currentFrame}`;
  }, [currentFrame, mirrorVideo]);

  return (
    <div className="relative w-full h-full bg-black rounded-lg overflow-hidden flex items-center justify-center">
      <canvas ref={canvasRef} className="max-w-full max-h-full" />
      {!cameraActive && (
        <div className="absolute inset-0 flex items-center justify-center text-gray-400 text-lg">
          Camera stopped — click "Start Camera" to begin
        </div>
      )}
      {cameraActive && !feedConnected && !currentFrame && (
        <div className="absolute inset-0 flex items-center justify-center text-gray-400 text-lg">
          Connecting to video feed...
        </div>
      )}
    </div>
  );
}
