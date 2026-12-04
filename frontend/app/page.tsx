import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export default async function HomePage() {
  const cookieStore = await cookies();
  if (cookieStore.get("access_token")?.value) {
    redirect("/new");
  }
  redirect("/login");
}
