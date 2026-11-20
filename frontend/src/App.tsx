import { Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Dashboard } from './pages/Dashboard';
import { DocumentCheck } from './pages/DocumentCheck';
import { Rules } from './pages/Rules';
import { RepoSubmission } from './pages/RepoSubmission';
import { Findings } from './pages/Findings';
import { FindingDetail } from './pages/FindingDetail';
import { EvidenceApprovals } from './pages/EvidenceApprovals';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="rules" element={<Rules />} />
        <Route path="check" element={<DocumentCheck />} />
        <Route path="repo" element={<RepoSubmission />} />
        <Route path="findings" element={<Findings />} />
        <Route path="findings/:findingId" element={<FindingDetail />} />
        <Route path="approvals" element={<EvidenceApprovals />} />
      </Route>
    </Routes>
  );
}
