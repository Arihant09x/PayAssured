import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, ChevronDown, ChevronUp, ShieldCheck, Terminal } from "lucide-react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import { extractApiErrorMessage } from "@/lib/errors";

const loginSchema = z.object({
  email: z.string().email("Enter a valid work email address"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export function LoginPage() {
  const { login, sessionExpired, clearSessionExpired } = useAuth();
  const navigate = useNavigate();
  const [showSetupGuide, setShowSetupGuide] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginFormValues) => {
    clearSessionExpired();
    try {
      await login(values.email, values.password);
      toast.success("Signed in to PayAssured IT Manager");
      navigate("/", { replace: true });
    } catch (err) {
      toast.error(extractApiErrorMessage(err, "Invalid email or password"));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-md space-y-4">
        <Card className="border bg-card shadow-2xl">
          <CardHeader className="space-y-3 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <ShieldCheck className="h-7 w-7" />
            </div>
            <CardTitle className="text-2xl font-bold">PayAssured IT Manager</CardTitle>
            <CardDescription>
              Sign in with your organization credentials to manage IT assets & SaaS governance
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-5">
            {sessionExpired && (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-300"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>Your session expired. Please sign in again to continue.</span>
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="email">Work Email</Label>
                <Input
                  id="email"
                  type="email"
                  autoComplete="email"
                  placeholder="name@company.com"
                  {...register("email")}
                />
                {errors.email && <p className="text-xs text-danger">{errors.email.message}</p>}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="password">Password</Label>
                <Input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  placeholder="••••••••••••"
                  {...register("password")}
                />
                {errors.password && <p className="text-xs text-danger">{errors.password.message}</p>}
              </div>

              <Button type="submit" className="w-full" disabled={isSubmitting}>
                {isSubmitting ? "Authenticating..." : "Sign in"}
              </Button>
            </form>

            <div className="border-t pt-4">
              <button
                type="button"
                onClick={() => setShowSetupGuide((prev) => !prev)}
                className="flex w-full items-center justify-between text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
              >
                <span className="flex items-center gap-1.5">
                  <Terminal className="h-3.5 w-3.5" />
                  First-run administrator initialization guide
                </span>
                {showSetupGuide ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
              </button>

              {showSetupGuide && (
                <div className="mt-3 space-y-2 rounded-lg border bg-background p-3 text-xs text-muted-foreground">
                  <p>
                    Initialize your first administrator account using your configured{" "}
                    <code className="text-foreground">ADMIN_EMAIL</code> and{" "}
                    <code className="text-foreground">ADMIN_PASSWORD</code> environment variables:
                  </p>
                  <pre className="overflow-x-auto rounded bg-card p-2 font-mono text-[11px] text-foreground">
                    python -m app.cli.init_admin{"\n"}python -m app.cli.seed_data
                  </pre>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
