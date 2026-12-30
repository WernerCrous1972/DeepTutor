"use client";

// My Study Buddy's front page. apply.py puts it in place of DeepTutor's login
// page; the sign-in behaviour below is the same as DeepTutor's.
import {
  Fragment,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type FormEvent,
} from "react";
import { Gabarito } from "next/font/google";
import { useRouter, useSearchParams } from "next/navigation";
import { useTranslation } from "react-i18next";
import { login, fetchAuthStatus, checkIsFirstUser } from "@/lib/auth";
import {
  inheritLoginHash,
  normalizeInternalReturnPath,
} from "@/shared/auth/return-url";
import styles from "./welcome.module.css";

const gabarito = Gabarito({ subsets: ["latin"], display: "swap" });

// x/y are the dot's place in the wide picture, tallX/tallY in the tall one (%).
const BUDDIES = [
  { name: "Maths", state: "Ready to help", text: "Algebra, functions, geometry and trig, one step at a time.", x: 67.7, y: 33.6, tallX: 66.6, tallY: 44.4 },
  { name: "Science", state: "Coming soon", text: "Physics and chemistry, from forces to reactions.", x: 46.7, y: 28.7, tallX: 39.9, tallY: 37.2 },
  { name: "Literature", state: "Coming soon", text: "Poems, novels and essays that say what you mean.", x: 59.7, y: 44, tallX: 28.2, tallY: 64.5 },
  { name: "Geography", state: "Coming soon", text: "Maps, climate and the world outside the window.", x: 82.8, y: 52.5, tallX: 70.7, tallY: 61 },
  { name: "Art", state: "Coming soon", text: "Ideas, techniques and the stories behind the work.", x: 87.8, y: 14.5, tallX: 81.3, tallY: 24.6 },
];

function BuddyDots() {
  const [open, setOpen] = useState<number | null>(null);
  const [place, setPlace] = useState<CSSProperties>({});
  const layer = useRef<HTMLDivElement>(null);
  const dots = useRef<(HTMLButtonElement | null)[]>([]);

  useEffect(() => {
    if (open === null) return;
    const close = () => setOpen(null);
    const onPointer = (event: PointerEvent) => {
      if (!layer.current?.contains(event.target as Node)) close();
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      dots.current[open]?.focus();
      close();
    };
    document.addEventListener("pointerdown", onPointer);
    document.addEventListener("keydown", onKey);
    window.addEventListener("resize", close);
    return () => {
      document.removeEventListener("pointerdown", onPointer);
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("resize", close);
    };
  }, [open]);

  function toggle(index: number) {
    const dot = dots.current[index];
    const stage = layer.current?.parentElement;
    if (open === index || !dot || !stage) {
      setOpen(null);
      return;
    }
    const box = stage.getBoundingClientRect();
    const at = dot.getBoundingClientRect();
    const width = 264;
    const centre = at.left - box.left + at.width / 2;
    const left = Math.max(12 - box.left, Math.min(centre - width / 2, box.width - width - 12));
    const top = at.top - box.top;
    // Low dots open upwards so the card stays clear of the text below.
    setPlace(
      top > box.height * 0.45
        ? { left, bottom: box.height - top + 6 }
        : { left, top: top + at.height + 6 },
    );
    setOpen(index);
  }

  const buddy = open === null ? null : BUDDIES[open];
  return (
    <div ref={layer}>
      {BUDDIES.map((item, index) => (
        <button
          key={item.name}
          ref={(node) => {
            dots.current[index] = node;
          }}
          type="button"
          className={styles.dot}
          aria-label={`${item.name} buddy`}
          aria-expanded={open === index}
          onClick={() => toggle(index)}
          style={
            {
              "--x": `${item.x}%`,
              "--y": `${item.y}%`,
              "--tall-x": `${item.tallX}%`,
              "--tall-y": `${item.tallY}%`,
              "--delay": `${index * 0.7}s`,
            } as CSSProperties
          }
        />
      ))}
      <div role="status">
        {buddy && (
          <div className={styles.card} style={place}>
            <h2>{buddy.name}</h2>
            <p className={styles.state}>{buddy.state}</p>
            <p>{buddy.text}</p>
          </div>
        )}
      </div>
    </div>
  );
}

// The buddies wave once, then the second video of them working repeats; it starts
// and ends on the first one's last frame. The picture stays underneath for while the
// videos load or if they can't play. TALL matches the picture's own switch below.
const TALL = "(max-width: 760px), (max-aspect-ratio: 1/1)";

function WavingScene() {
  const [shape, setShape] = useState<"wide" | "tall" | null>(null);
  const [playing, setPlaying] = useState(false);
  const [working, setWorking] = useState(false);
  const loop = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    const tall = window.matchMedia(TALL);
    const still = window.matchMedia("(prefers-reduced-motion: reduce)");
    const saving = (navigator as { connection?: { saveData?: boolean } }).connection?.saveData;
    const update = () => {
      setPlaying(false);
      setWorking(false);
      setShape(still.matches || saving ? null : tall.matches ? "tall" : "wide");
    };
    update();
    tall.addEventListener("change", update);
    still.addEventListener("change", update);
    return () => {
      tall.removeEventListener("change", update);
      still.removeEventListener("change", update);
    };
  }, []);

  if (!shape) return null;
  const quiet = {
    muted: true,
    playsInline: true,
    disablePictureInPicture: true,
    disableRemotePlayback: true,
    "aria-hidden": true,
    tabIndex: -1,
  };
  return (
    <Fragment key={shape}>
      <video
        {...quiet}
        className={styles.wave}
        data-playing={playing}
        src={`/brand/welcome/scene-${shape}-wave.mp4`}
        autoPlay
        onPlaying={() => setPlaying(true)}
        onEnded={() => loop.current?.play().catch(() => {})}
      />
      <video
        {...quiet}
        ref={loop}
        className={styles.wave}
        data-playing={working}
        src={`/brand/welcome/scene-${shape}-loop.mp4`}
        preload={playing ? "auto" : "none"}
        loop
        onPlaying={() => setWorking(true)}
      />
    </Fragment>
  );
}

function LoginPageContent() {
  const { t } = useTranslation();
  const router = useRouter();
  const searchParams = useSearchParams();
  const next = normalizeInternalReturnPath(searchParams.get("next"));
  const resolvedNext = useCallback(
    () =>
      inheritLoginHash(
        next,
        typeof window === "undefined" ? "" : window.location.hash,
      ),
    [next],
  );
  const registered = searchParams.get("registered") === "1";

  const [showForm, setShowForm] = useState(registered);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  const usernameField = useRef<HTMLInputElement>(null);

  useEffect(() => {
    // If already authenticated, skip login
    fetchAuthStatus().then((status) => {
      if (status?.authenticated) {
        router.replace(resolvedNext());
        return;
      }
      // No users registered yet: send straight to the registration page
      checkIsFirstUser().then((first) => {
        if (first) router.replace("/register");
      });
    });
  }, [router, resolvedNext]);

  useEffect(() => {
    if (!showForm) return;
    usernameField.current?.focus({ preventScroll: true });
    form.current?.scrollIntoView({ block: "nearest" });
  }, [showForm]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setLoading(true);

    const result = await login(username, password);

    if (result.ok) {
      // A password an admin assigned is temporary, so go straight to changing it.
      router.replace(
        result.mustChangePassword ? "/profile?change=1" : resolvedNext(),
      );
    } else {
      setError(result.error ?? t("Login failed"));
      setLoading(false);
    }
  }

  return (
    <main className={`${styles.page} ${gabarito.className}`}>
      <header className={styles.top}>
        <div className={styles.brand}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/brand/welcome/head.webp" alt="" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/brand/welcome/wordmark.webp" alt="My Study Buddy" />
        </div>
        {!showForm && (
          <button type="button" className={styles.link} onClick={() => setShowForm(true)}>
            Log in
          </button>
        )}
      </header>

      <div className={styles.stage}>
        <picture>
          <source
            media={TALL}
            srcSet="/brand/welcome/scene-tall.webp"
          />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/brand/welcome/scene-wide.webp"
            alt="A student high-fives a robot study buddy in a sunny study loft. Two more students study maths and geography with robots, while other robots read, paint and do science."
          />
        </picture>
        <WavingScene />
        <BuddyDots />
      </div>

      <section className={styles.copy}>
        {!showForm ? (
          <>
            <h1>Learning is better together</h1>
            <p>
              Your study buddy gives you hints, checks your working and cheers
              you on until it clicks.
            </p>
            <button type="button" className={styles.go} onClick={() => setShowForm(true)}>
              Start learning
            </button>
          </>
        ) : (
          <form ref={form} className={styles.form} onSubmit={handleSubmit}>
            <h1>Welcome back!</h1>
            {registered && (
              <p className={styles.message} role="status">
                {t("Account created! Sign in to continue.")}
              </p>
            )}
            <label htmlFor="username">{t("Email or username")}</label>
            <input
              ref={usernameField}
              id="username"
              type="text"
              autoComplete="username"
              autoCapitalize="none"
              required
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
            <label htmlFor="password">{t("Password")}</label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            {error && (
              <p className={styles.message} role="alert">
                {error}
              </p>
            )}
            <button type="submit" className={styles.go} disabled={loading}>
              {loading ? "Logging in…" : "Log in"}
            </button>
            <p className={styles.note}>
              No account yet? Ask the person who runs My Study Buddy to add you.
            </p>
            <div className={styles.foot}>
              <button type="button" className={styles.link} onClick={() => setShowForm(false)}>
                Back
              </button>
              <span>Built on DeepTutor</span>
            </div>
          </form>
        )}
      </section>
    </main>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<main className={styles.page} />}>
      <LoginPageContent />
    </Suspense>
  );
}
