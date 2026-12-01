import { lazy, Suspense } from "react";

const load = () => import("./Scenes");
const L = {
  HeroScene: lazy(() => load().then((m) => ({ default: m.HeroScene }))),
  AuthScene: lazy(() => load().then((m) => ({ default: m.AuthScene }))),
  BadgeScene: lazy(() => load().then((m) => ({ default: m.BadgeScene }))),
};
const wrap = (C) => function Lazy3D(props) {
  return <Suspense fallback={null}><C {...props} /></Suspense>;
};
export const HeroScene = wrap(L.HeroScene);
export const AuthScene = wrap(L.AuthScene);
export const BadgeScene = wrap(L.BadgeScene);
export { default as Tilt } from "./Tilt";
