"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import * as React from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import {
  Button, Card, CardContent, CardHeader, CardTitle, Input, Label,
} from "@/components/ui";
import { useRegisterDocument, useToast } from "@/hooks";
import type { Role } from "@/types/api";

/**
 * Document registration form. UI validation only (Zod) — the BACKEND performs the
 * authoritative validation, checksum, dedup, and registration. The frontend just encodes the
 * file and posts it.
 */
const schema = z.object({
  title: z.string().min(1, "Title is required").max(500),
  content_type: z.string().min(1),
  language: z.string().min(2).max(16),
  source_authority: z.string().optional(),
});
type FormValues = z.infer<typeof schema>;

const ROLES: Role[] = ["student", "trainer", "administrator", "stakeholder"];

export function UploadForm() {
  const { toast } = useToast();
  const register = useRegisterDocument();
  const [file, setFile] = React.useState<File | null>(null);
  const [roles, setRoles] = React.useState<Role[]>(["student"]);

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { title: "", content_type: "text/plain", language: "en", source_authority: "" },
  });

  const onSubmit = async (values: FormValues) => {
    if (!file) { toast({ title: "Choose a file", variant: "warning" }); return; }
    const content_base64 = await fileToBase64(file);
    register.mutate(
      {
        title: values.title,
        content_type: values.content_type,
        language: values.language,
        role_scopes: roles,
        tags: [],
        source_authority: values.source_authority || null,
        content_base64,
      },
      {
        onSuccess: (res) =>
          toast({
            title: res.status === "registered" ? "Document registered" : `Result: ${res.status}`,
            description: res.errors.join(", ") || undefined,
            variant: res.status === "registered" ? "success" : "warning",
          }),
        onError: (e) => toast({ title: "Registration failed", description: String(e), variant: "destructive" }),
      },
    );
  };

  return (
    <Card>
      <CardHeader><CardTitle>Register a document</CardTitle></CardHeader>
      <CardContent>
        <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-1">
            <Label htmlFor="title">Title</Label>
            <Input id="title" {...form.register("title")} />
            {form.formState.errors.title ? <p className="text-xs text-destructive">{form.formState.errors.title.message}</p> : null}
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <Label htmlFor="content_type">Content type</Label>
              <Input id="content_type" {...form.register("content_type")} />
            </div>
            <div className="space-y-1">
              <Label htmlFor="language">Language</Label>
              <Input id="language" {...form.register("language")} />
            </div>
          </div>
          <div className="space-y-1">
            <Label htmlFor="file">File</Label>
            <Input id="file" type="file" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </div>
          <fieldset className="space-y-1">
            <legend className="text-sm font-medium">Role scope</legend>
            <div className="flex flex-wrap gap-3">
              {ROLES.map((r) => (
                <label key={r} className="flex items-center gap-1.5 text-sm">
                  <input type="checkbox" checked={roles.includes(r)}
                    onChange={(e) => setRoles((prev) => (e.target.checked ? [...prev, r] : prev.filter((x) => x !== r)))} />
                  {r}
                </label>
              ))}
            </div>
          </fieldset>
          <Button type="submit" disabled={register.isPending}>Register</Button>
        </form>
      </CardContent>
    </Card>
  );
}

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",")[1] ?? "");
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}
