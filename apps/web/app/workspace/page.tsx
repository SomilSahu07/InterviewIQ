import Workspace from "../../components/Workspace";
export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ section?: string; id?: string }>;
}) {
  const { section, id } = await searchParams;
  return (
    <Workspace
      section={section || "overview"}
      initialId={id ? Number(id) : undefined}
    />
  );
}
