"use client";

// The first page after login. Someone who isn't an admin and has exactly one
// study buddy goes straight to that buddy; everyone else goes to the normal
// chat. apply.py points "/" here instead of "/chat".
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { fetchAuthStatus } from "@/lib/auth";
import { listPartners } from "@/lib/partners-api";

const CHAT = "/chat";

async function firstPage(): Promise<string> {
  try {
    const status = await fetchAuthStatus();
    if (!status?.enabled || !status.authenticated || status.is_admin) return CHAT;
    const buddies = await listPartners();
    return buddies.length === 1
      ? `/partners/${encodeURIComponent(buddies[0].partner_id)}`
      : CHAT;
  } catch {
    return CHAT;
  }
}

export default function StartPage() {
  const router = useRouter();

  useEffect(() => {
    let active = true;
    void firstPage().then((path) => {
      if (active) router.replace(path);
    });
    return () => {
      active = false;
    };
  }, [router]);

  return null;
}
