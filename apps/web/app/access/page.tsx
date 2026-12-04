import Brand from "../../components/Brand";
import AccessForm from "../../components/AccessForm";
export default async function Access({
  searchParams,
}: {
  searchParams: Promise<{ mode?: string }>;
}) {
  const { mode } = await searchParams;
  return (
    <main className="accesspage">
      <div className="accesscard">
        <Brand />
        <AccessForm key={mode} mode={mode || "login"} />
      </div>
    </main>
  );
}
