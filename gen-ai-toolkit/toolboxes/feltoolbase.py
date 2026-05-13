# -*- coding: utf-8 -*-

import arcpy
from gait import Encoder, FELTextMeta, KBManager, TextMeta, VSS


class FELToolBase:
    """Base class for FEL0/1/2 tools that add individual entries to the knowledge base.

    Subclasses must set ``fel_dir`` and implement ``_create_entry`` and ``_log_entry``.
    """

    fel_dir: str = ""  # e.g. "FEL0", "FEL1", "FEL2"

    def __init__(self):
        self._kb_manager = KBManager.load()

    def isLicensed(self):
        return True

    def updateParameters(self, parameters):
        return

    def updateMessages(self, parameters):
        return

    def postExecute(self, parameters):
        return

    def _create_entry(self, parameters) -> TextMeta:
        """Create a TextMeta entry from the tool parameters.

        :param parameters: List of arcpy parameter objects.
        :returns: A TextMeta instance to add to the knowledge base.
        """
        raise NotImplementedError

    def _log_entry(self, parameters) -> None:
        """Log tool-specific details after a successful add.

        :param parameters: List of arcpy parameter objects.
        """
        raise NotImplementedError

    def execute(self, parameters, _):
        text_value = parameters[0].valueAsText
        kb_name_value = parameters[-1].valueAsText
        kb_path_value = self._kb_manager.get_entry(kb_name_value).kb_path

        new_entry = self._create_entry(parameters)

        try:
            try:
                fel_text_meta = FELTextMeta.load(kb_path_value, self.fel_dir)
            except Exception:
                fel_text_meta = FELTextMeta(examples=[], fel_dir=self.fel_dir)

            try:
                vss = VSS.load(kb_path_value, self.fel_dir)
            except Exception:
                vss = VSS.instance()

            fel_text_meta += new_entry

            encoder = Encoder.instance()
            new_embedding = encoder.encode_document(text_value)
            vss += new_embedding

            fel_text_meta.dump(kb_path_value)
            vss.dump(kb_path_value, self.fel_dir)

            arcpy.AddMessage(
                f"Successfully added {self.fel_dir} entry to {kb_path_value}/{self.fel_dir}"
            )
            arcpy.AddMessage(f"Text: {text_value}")
            self._log_entry(parameters)
            arcpy.AddMessage(f"Embeddings shape: {vss.corpus_embeddings.shape}")
        except Exception as e:
            arcpy.AddError(f"Error adding {self.fel_dir} entry: {e}")
