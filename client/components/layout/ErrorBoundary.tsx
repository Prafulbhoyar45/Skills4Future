"use client";
import { AlertTriangle } from "lucide-react";
import * as React from "react";
import { Button } from "@/components/ui";

interface State { hasError: boolean; }

/** Client error boundary for feature subtrees (route-level errors use app/error.tsx). */
export class ErrorBoundary extends React.Component<{ children: React.ReactNode }, State> {
  override state: State = { hasError: false };
  static getDerivedStateFromError(): State { return { hasError: true }; }
  override componentDidCatch(error: unknown) { console.error("UI error boundary:", error); }
  override render() {
    if (this.state.hasError) {
      return (
        <div role="alert" className="flex flex-col items-center gap-3 p-10 text-center">
          <AlertTriangle className="size-8 text-destructive" />
          <p className="font-medium">Something went wrong.</p>
          <Button variant="outline" onClick={() => this.setState({ hasError: false })}>Try again</Button>
        </div>
      );
    }
    return this.props.children;
  }
}
