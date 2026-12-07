import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "./api";
import { addMinutes } from "./format";
import type { Meta } from "./types";

type PlantClock = {
  meta: Meta | null;
  asOf: string;
  setAsOf: (value: string) => void;
  playing: boolean;
  setPlaying: (value: boolean) => void;
  hours: number;
  setHours: (value: number) => void;
};

const PlantContext = createContext<PlantClock | null>(null);

export function PlantProvider({ children }: { children: ReactNode }) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [asOf, setAsOf] = useState("");
  const [playing, setPlaying] = useState(false);
  const [hours, setHours] = useState(48);

  useEffect(() => {
    api<Meta>("/api/meta").then((value) => {
      setMeta(value);
      setAsOf(value.end);
    });
  }, []);

  useEffect(() => {
    if (!playing || !meta) return;
    const timer = window.setInterval(() => {
      setAsOf((prev) => {
        if (!prev) return prev;
        const next = addMinutes(prev, 30);
        if (next >= meta.end) {
          setPlaying(false);
          return meta.end;
        }
        return next;
      });
    }, 800);
    return () => window.clearInterval(timer);
  }, [playing, meta]);

  return (
    <PlantContext.Provider value={{ meta, asOf, setAsOf, playing, setPlaying, hours, setHours }}>
      {children}
    </PlantContext.Provider>
  );
}

export function usePlant() {
  const value = useContext(PlantContext);
  if (!value) throw new Error("clock missing");
  return value;
}

export function useQuery<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!path) return;
    let live = true;
    api<T>(path)
      .then((value) => {
        if (live) setData(value);
      })
      .catch((err: Error) => {
        if (live) setError(err.message);
      });
    return () => {
      live = false;
    };
  }, [path]);
  return { data, error };
}
