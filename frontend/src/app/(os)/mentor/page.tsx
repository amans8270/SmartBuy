"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function MentorPage() {
  return (
    <SimpleModulePage
      title="Mentor AI"
      subtitle="Today's coaching context"
      queryKey={["mentor", "today"]}
      path="/mentor/context/today"
    />
  );
}
