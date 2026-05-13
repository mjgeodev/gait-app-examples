import { useTranslation } from 'react-i18next';
import { Select, Text } from '@radix-ui/themes';
import GlassDialog from '../GlassDialog/GlassDialog';
import { StyledSettingsPanelContainer, selectContentStyles } from './StyledSettingsPanel';
import { useMeta } from '../../contexts/MetaContext';

interface SettingsProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const SettingsPanel = ({ open, onOpenChange }: SettingsProps) => {
  const { t } = useTranslation();
  const {
    knowledgeBase,
    setKnowledgeBase,
    graphName,
    setGraphName,
    kbList,
    graphList,
    kbStatus,
    kbError
  } = useMeta();

  const kbContent = () => {
    switch (kbStatus) {
      case 'loading':
        return <p>{t('settings.kbLoading')}</p>;
      case 'error':
        return <p role="alert">{t('settings.kbError', { detail: kbError })}</p>;
      case 'available':
        return (
          <>
            <Text as="label" size="2" weight="medium">{t('settings.knowledgeBase')}</Text>
            <Select.Root value={knowledgeBase || undefined} onValueChange={setKnowledgeBase}>
              <Select.Trigger placeholder={t('settings.selectKB')} variant="surface" />
              <Select.Content variant="soft" position="popper" style={selectContentStyles}>
                {kbList.map((kb) => (
                  <Select.Item key={kb.kb_name} value={kb.kb_name}>
                    {kb.kb_name}
                  </Select.Item>
                ))}
              </Select.Content>
            </Select.Root>

            <Text as="label" size="2" weight="medium">{t('settings.graph')}</Text>
            <Select.Root value={graphName || undefined} onValueChange={setGraphName} disabled={!knowledgeBase}>
              <Select.Trigger placeholder={t('settings.selectGraph')} variant="surface" />
              <Select.Content variant="soft" position="popper" style={selectContentStyles}>
                {graphList.map((name) => (
                  <Select.Item key={name} value={name}>
                    {name}
                  </Select.Item>
                ))}
              </Select.Content>
            </Select.Root>
          </>
        );
      case 'legacy':
        return <p>{t('settings.legacyMode')}</p>;
    }
  };

  return (
    <GlassDialog
      title={t('settings.title')}
      type="settings"
      open={open}
      onOpenChange={onOpenChange}
    >
      <StyledSettingsPanelContainer>
        {kbContent()}
      </StyledSettingsPanelContainer>
    </GlassDialog>
  );
};

export default SettingsPanel;
