export const metadata = { title: "BCH Store Analytics", description: "Footfall + conversion pilot" };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, fontFamily: "ui-sans-serif, system-ui, Arial", background: "#0f1211", color: "#eef0ec" }}>
        {children}
      </body>
    </html>
  );
}
