---
icon: material/help-circle-outline
---

# Frequently Asked Questions

Common questions about implementing, using, and managing the Generative AI Toolkit in your organization.

---

## Understanding the Toolkit

### Q: What is the Generative AI Toolkit?

**A:** The Generative AI Toolkit is an Esri Professional Services offering that enables natural language spatial analysis. It's not a single application, but a modular platform that brings AI capabilities to your spatial and business data. Users can ask questions like "Show me parcels within 200 feet of rivers" in plain English, and the system automatically performs the spatial analysis and displays results.

The toolkit consists of AI agents, spatial analysis tools, and interfaces that work together to democratize GIS analysis - making location intelligence accessible to anyone, not just GIS specialists.

### Q: How is this different from ChatGPT or other AI tools?

**A:** While general AI tools like ChatGPT provide broad conversational capabilities, the Generative AI Toolkit is purpose-built for spatial analysis with several key differences:

- **Your Private Data**: Works exclusively with your organization's data - nothing is sent to external services
- **Spatial Intelligence**: Built specifically for geographic analysis and location-based queries
- **Action-Oriented**: Actually performs spatial analysis and returns real results, not just explanations
- **Enterprise Integration**: Connects directly to your GIS systems, databases, and workflows
- **Domain Expertise**: Understands spatial concepts, coordinate systems, and GIS terminology

### Q: What's the difference between an "Agent" and a "Tool"?

**A:** Think of an **Agent** as an intelligent assistant that can perform complex, multi-step tasks to achieve a goal. Agents can reason, make decisions, and coordinate multiple actions.

A **Tool** is a specific function or capability that agents can use - like querying a database, performing a spatial calculation, or accessing an external API.

For example, a "Site Analysis Agent" might use tools for geocoding addresses, calculating buffers, querying property databases, and generating reports - orchestrating all these tools to answer "Where should we build our next store?"

---

## Data Security and Privacy

### Q: Is my data safe with the Generative AI Toolkit?

**A:** Yes, your data security is a core design principle:

- **Data Never Leaves Your Environment**: All processing occurs within your controlled infrastructure
- **No Training on Your Data**: Your information is never used to train public AI models

The AI models access your data only to answer your specific questions, similar to how a human analyst would query a database - but the data never leaves your secure environment.

### Q: What happens to our queries and conversations?

**A:** Query handling depends on your deployment configuration:

- **Queries**: Processed locally within your environment and not stored by external AI providers
- **Conversation History**: Maintained in your systems according to your data retention policies
- **Audit Trails**: Complete logging available for compliance and security monitoring

### Q: Can we control what data the AI can access?

**A:** Absolutely. The toolkit provides multiple levels of data access control:

- **Layer-Level Access**: Control which data layers are available to the AI
- **ArcGIS Group Permissions**: Different users can have access to different datasets based on their group within your ArcGIS organization. 

---

## Implementation and Requirements

### Q: Do I need a team of data scientists to use the Generative AI Toolkit?

**A:** Not necessarily. The toolkit is designed for different skill levels:

**For End Users**: No technical knowledge required - just ask questions in plain English

**For Implementation**: You'll need some technical expertise for:

- Initial data preparation and configuration
- Setting up the knowledge base using GAITAdmin tools
- Configuring integrations with your existing systems

**For Customization**: Advanced scenarios may benefit from developers who can:

- Create custom agents and tools
- Are comfortable in Python 

Esri Professional Services can handle much of the technical implementation, and we provide training to help your team become self-sufficient.

### Q: What are the technical requirements?

See **[System Requirements](system.md)**.

### Q: How long does an Esri Professional Services implementation take?

**A:** Implementation follows a phased approach:

**Phase 1: Workshop (3 days)**

- Review use cases and data
- Initial configuration and knowledge base setup
- Immediate proof of concept

**Phase 2: Proof of Concept (2-4 weeks)**

- Working demo with your actual data
- Validation of key use cases
- User feedback and refinement

**Phase 3: Pilot Deployment (6-8 weeks)**

- Production system for key workflows
- User training and adoption
- Performance optimization

**Phase 4: Enterprise Rollout (3-6 months)**

- Organization-wide deployment
- Advanced integrations
- Ongoing support and enhancement

Total time from start to full deployment: typically 4-7 months.

---

## Data Preparation and Quality

### Q: How do I get my data ready for the Generative AI Toolkit?

**A:** Data preparation is critical for successful implementation:

**Data Quality Requirements:**

- **Clean Data**: Remove or handle null values, inconsistent categories
- **No PII**: Ensure personally identifiable information is removed or anonymized
- **Consistent Formatting**: Standardize date formats, coordinate systems, field names
- **Complete Attribution**: Ensure important fields have good data coverage

**Data Formats Supported:**

- Feature classes in ArcGIS Pro projects
- Shapefiles, geodatabases, and other GIS formats
- CSV files with location information
- Database connections (PostGIS, DuckDB, SQL Server Spatial, etc.)

### Q: What if our data quality isn't perfect?

**A:** The toolkit can work with imperfect data, but quality affects results:

**Common Issues and Solutions:**

- **Missing Values**: System can handle some gaps, but critical fields should be complete
- **Inconsistent Categories**: AI can often interpret variations, but standardization improves accuracy
- **Outdated Information**: Results reflect data currency - establish update processes
- **Incomplete Coverage**: System works with partial datasets but may miss relevant features

**Improvement Strategies:**

- Start with your highest-quality datasets
- Implement incremental data improvement processes

---

## Usage and Performance

### Q: What if the AI generates something that's factually incorrect?

**A:** Inaccurate responses (called "hallucinations") are minimized through several mechanisms:

**Prevention Measures:**

- **Structured Queries**: AI generates formal database queries rather than guessing
- **Knowledge Base Training**: System learns from your specific data patterns and terminology

**When Issues Occur:**

- **Report Problems**: Use feedback mechanisms to flag incorrect responses
- **Refine Knowledge Base**: Add better examples and training data
- **Improve Data Quality**: Address underlying data issues that cause confusion

### Q: How can I monitor how my team is using the toolkit?

**A:** The toolkit provides comprehensive usage monitoring via an admin dashboard for looking at user activity and feedback on prompts.

### Q: Are there any usage limits I should be aware of?

**A:** Usage limits depend on your deployment configuration and underlying services:

**API Rate Limits:**

- **LLM Provider Limits**: Azure OpenAI, OpenAI, etc. have request rate limits
- **Token Consumption**: Complex queries use more AI model tokens
- **Concurrent Users**: System performance scales with simultaneous usage

**System Performance Limits:**

- **Data Size**: Very large datasets may require optimization strategies
- **Complex Queries**: Multi-step spatial analysis may take longer to process
- **Real-time Requirements**: Some queries may need caching for immediate response

---

## Troubleshooting and Support

### Q: What should I do if queries aren't returning good results?

**A:** Poor results usually indicate knowledge base or data quality issues:

1. **Try Rephrasing**: Use different terms or more specific language
2. **Check Spelling**: Verify location names and technical terms
3. **Improve Metadata**: Use GAITAdmin tools to create better query examples

If you need more help reach out Esri professional services for knowledge base optimization

### Q: Who do I contact for support?

**A:** Support resources depend on your service agreement. 

**Support Email**: GenerativeAIToolkit@esri.com

### Q: How do we train our team to use this effectively?

**A:** Effective training combines hands-on practice with understanding of capabilities:

**Training Program Structure:**

**Phase 1: Introduction (1-2 hours)**

- **Conceptual Overview**: What the system does and why it's valuable
- **Basic Interface**: How to access and navigate the system
- **Simple Queries**: Practice with straightforward location questions

**Phase 2: Skill Building (Half-day workshop)**

- **Query Patterns**: Learn effective ways to ask different types of questions
- **Results Interpretation**: Understanding maps, data, and system responses
- **Problem Solving**: What to do when queries don't work as expected

**Phase 3: Advanced Usage (Ongoing)**

- **Complex Scenarios**: Multi-criteria queries and analysis workflows
- **Integration**: Using results in reports, presentations, and decision-making
- **Optimization**: Developing personal query libraries and best practices

**Training Materials:**

- **Hands-on Exercises**: Using actual organizational data and use cases
- **Query Examples**: Library of successful patterns for different business needs
- **Troubleshooting Guide**: Common issues and solutions
- **Best Practices**: Tips from experienced users

**Ongoing Support:**

- **Champions Program**: Train power users who can help colleagues
- **Regular Check-ins**: Periodic sessions to address questions and share improvements
- **Use Case Sharing**: Internal presentations of successful applications

---

## Cost and Licensing

### Q: How much does the Generative AI Toolkit cost?

**A:** Pricing depends on deployment size, usage patterns, and service level:

- **Generative AI Toolkit License**: Annual licensing based on organizational size
- **Professional Services**: Implementation, training, and customization
- **Infrastructure**: Hosting, compute resources, and storage requirements
- **AI Model Usage**: Costs for Azure OpenAI, OpenAI, or other LLM providers

For specific pricing information, contact your Esri representative or Professional Services team.

### Q: What's included in ongoing support?

**A:** Support levels vary by service agreement:

The goal is to ensure your organization gets maximum value from the toolkit investment through both technology and knowledge transfer. For specific pricing information, contact your Esri representative or Professional Services team.

---

## Getting More Value

### Q: How can we expand our use of the toolkit over time?

**A:** Successful organizations typically follow an expansion pathway:

**Year 1: Foundation**

- **Core Use Cases**: Establish 3-5 primary applications
- **User Adoption**: Train initial user community
- **Data Quality**: Improve and expand available datasets
- **Process Integration**: Incorporate into key business workflows

**Year 2: Expansion**

- **New Departments**: Extend to additional organizational units
- **Advanced Workflows**: Multi-step analysis and decision support
- **External Integration**: Connect to partner systems and data sources
- **Custom Development**: Build specialized tools for unique requirements

**Year 3: Optimization**

- **Automation**: Reduce manual processes through AI workflow automation
- **Real-time Integration**: Connect live data feeds and sensor networks
- **Predictive Analytics**: Use AI for forecasting and scenario planning
- **Organization-wide Intelligence**: Become a data-driven spatial organization

**Success Factors:**

- **Executive Sponsorship**: Leadership support for adoption and expansion
- **Champion Network**: Power users who drive adoption and provide peer support
- **Continuous Improvement**: Regular assessment and enhancement of capabilities
- **Knowledge Sharing**: Internal conferences, case studies, and best practice sharing

The toolkit grows more valuable as your organization develops spatial intelligence as a core competency, moving from asking questions to making better decisions to transforming how work gets done.

---

For additional questions or support, contact **GenerativeAIToolkit@esri.com** or your designated support representative.