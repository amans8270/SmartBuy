"use client";

import React, { useEffect, useRef } from "react";
import Lenis from "lenis";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import "lenis/dist/lenis.css";

export function SmoothScroll({ children }: { children: React.ReactNode }) {
  const lenisRef = useRef<Lenis | null>(null);

  useEffect(() => {
    // Register GSAP ScrollTrigger
    gsap.registerPlugin(ScrollTrigger);

    // Initialize Lenis smooth scroll
    const lenis = new Lenis({
      duration: 1.2,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)), // Smooth exponential ease-out
      orientation: "vertical",
      gestureOrientation: "vertical",
      smoothWheel: true,
      wheelMultiplier: 1.0,
      touchMultiplier: 1.8,
    });

    lenisRef.current = lenis;

    // Connect Lenis to GSAP ScrollTrigger updates
    lenis.on("scroll", ScrollTrigger.update);

    // Synchronize GSAP ticker with Lenis rAF loop
    const updateRaf = (time: number) => {
      lenis.raf(time * 1000);
    };

    gsap.ticker.add(updateRaf);
    gsap.ticker.lagSmoothing(0);

    // GSAP ScrollTrigger animations for Landing Page sections
    const ctx = gsap.context(() => {
      // 1. Hero Section stagger reveal on page load
      const heroTimeline = gsap.timeline({ defaults: { ease: "power3.out", duration: 1.0 } });
      heroTimeline
        .fromTo("#hero h1", { opacity: 0, y: 35 }, { opacity: 1, y: 0, delay: 0.1 })
        .fromTo("#hero p", { opacity: 0, y: 25 }, { opacity: 1, y: 0 }, "-=0.7")
        .fromTo("#hero .btn-primary, #hero .btn-outline", { opacity: 0, y: 20 }, { opacity: 1, y: 0, stagger: 0.15 }, "-=0.6");

      // 2. Animate sections as they scroll into view
      const sections = document.querySelectorAll<HTMLElement>("section");
      sections.forEach((section) => {
        if (section.id === "hero") return; // Hero handles its own entrance

        // Select section header & content elements to animate
        const elementsToAnimate = section.querySelectorAll<HTMLElement>(
          "h2, p, .badge, .glass-card-warm, button, article, [data-gsap='reveal']"
        );

        if (elementsToAnimate.length > 0) {
          gsap.fromTo(
            elementsToAnimate,
            { opacity: 0, y: 40, scale: 0.98 },
            {
              opacity: 1,
              y: 0,
              scale: 1,
              duration: 0.85,
              stagger: 0.08,
              ease: "power3.out",
              scrollTrigger: {
                trigger: section,
                start: "top 82%",
                toggleActions: "play none none reverse",
              },
            }
          );
        }
      });
    });

    // Handle smooth anchor links across landing page buttons/nav
    const handleAnchorClick = (e: MouseEvent) => {
      const target = e.target as HTMLElement | null;
      const anchor = target?.closest<HTMLAnchorElement>("a[href^='#']");
      if (anchor) {
        const targetId = anchor.getAttribute("href");
        if (targetId && targetId !== "#") {
          const targetEl = document.querySelector(targetId);
          if (targetEl) {
            e.preventDefault();
            lenis.scrollTo(targetEl as HTMLElement, {
              offset: -40,
              duration: 1.4,
            });
          }
        }
      }
    };

    document.addEventListener("click", handleAnchorClick);

    return () => {
      document.removeEventListener("click", handleAnchorClick);
      ctx.revert();
      gsap.ticker.remove(updateRaf);
      lenis.destroy();
    };
  }, []);

  return <>{children}</>;
}
