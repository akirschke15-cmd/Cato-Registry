import { Link } from "react-router-dom";

function NotFoundPage() {
  return (
    <main className="flex flex-col items-center justify-center min-h-screen p-8">
      <h1 className="text-4xl font-bold mb-4">404</h1>
      <p className="text-gray-400 mb-6">Page not found.</p>
      <Link
        to="/dashboard"
        className="text-swa-blue hover:text-swa-blue-light underline"
      >
        Back to Dashboard
      </Link>
    </main>
  );
}

export default NotFoundPage;
