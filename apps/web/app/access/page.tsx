import Brand from "../../components/Brand";
import AccessForm from "../../components/AccessForm";
export default async function Access({
  searchParams,
}: {
  searchParams: Promise<{ mode?: string; section?: string }>;
}) {
  const { mode, section } = await searchParams;
  return (
    <main className="accesspage">
      <div className="accesscard">
        <Brand />
        <AccessForm key={mode} section={section} mode={mode || "login"} />
      </div>
    </main>
  );
}
