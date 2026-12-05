import { NextRequest, NextResponse } from "next/server";

const PROTECTED_PREFIXES = ["/new", "/result", "/history", "/account"];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const isProtected = PROTECTED_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );

  if (isProtected && !request.cookies.get("access_token")?.value) {
    const loginUrl = new URL("/login", request.url);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/new/:path*", "/result/:path*", "/history/:path*", "/account/:path*"],
};
