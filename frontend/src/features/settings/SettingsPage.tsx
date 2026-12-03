import {
  useBot,
  useBrokers,
  useEngine,
  useQuotexLogin,
  useSecrets,
  useSettings,
  useStatus,
  useTelegramLogin,
} from '../../api/queries'
import { DataState } from '../../components/DataState'
import { useIsAdmin } from '../auth/useAuthUser'
import { BotPanel } from './BotPanel'
import { BrokersPanel } from './BrokersPanel'
import { DerivPanel } from './DerivPanel'
import { EnginePanel } from './EnginePanel'
import { EnvLoginsNotice } from './EnvLoginsNotice'
import { QuotexPanel } from './QuotexPanel'
import { SecretsPanel } from './SecretsPanel'
import { SettingsForm } from './SettingsForm'
import { TelegramPanel } from './TelegramPanel'

export default function SettingsPage() {
  const engine = useEngine()
  const status = useStatus()
  const telegram = useTelegramLogin()
  const quotex = useQuotexLogin()
  const admin = useIsAdmin()
  const settings = useSettings(admin)
  const bot = useBot(admin)
  const secrets = useSecrets()
  const brokers = useBrokers()
  return (
    <section aria-labelledby="settings-heading">
      <h1 id="settings-heading">Settings</h1>
      <p className="lead">
        {admin
          ? 'What used to be edited in backend/.env is changed here.'
          : 'Your own engine and logins: nothing here is shared with anybody else.'}
      </p>
      {admin && <EnvLoginsNotice />}
      <DataState query={engine}>
        {(info) => <EnginePanel engine={info} account={status.data?.account_type ?? 'demo'} />}
      </DataState>
      <DataState query={brokers}>{(data) => <BrokersPanel data={data} />}</DataState>
      <DataState query={telegram}>{(data) => <TelegramPanel status={data} />}</DataState>
      {admin && <DataState query={settings}>{(data) => <SettingsForm data={data} />}</DataState>}
      {admin && <DataState query={bot}>{(data) => <BotPanel bot={data} />}</DataState>}
      <DataState query={secrets}>{(data) => <SecretsPanel data={data} />}</DataState>
      <DataState query={quotex}>{(data) => <QuotexPanel status={data} />}</DataState>
      <DataState query={secrets}>{(data) => <DerivPanel data={data} />}</DataState>
    </section>
  )
}
