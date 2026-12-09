// Channel_Generator_UniV
#include "PHASIC++/Channels/Single_Channel.H"
#include "ATOOLS/Org/Run_Parameter.H"
#include "ATOOLS/Org/MyStrStream.H"
#include "ATOOLS/Org/Scoped_Settings.H"
#include "PHASIC++/Channels/Channel_Elements.H"
#include "PHASIC++/Channels/Vegas.H"

using namespace PHASIC;
using namespace ATOOLS;

namespace PHASIC {
  class C2_1 : public Single_Channel {
    double m_salpha,m_thexp;
    Info_Key m_kI_2_3,m_kZR23_91;
    Vegas* p_vegas;
  public:
    C2_1(int,int,Flavour*,Integration_Info * const);
    ~C2_1();
    void   GenerateWeight(Vec4D *,Cut_Data *);
    void   GeneratePoint(Vec4D *,Cut_Data *,double *);
    void   AddPoint(double);
    void   MPISync()                 { p_vegas->MPISync(); }
    void   Optimize()                { p_vegas->Optimize(); } 
    void   EndOptimize()             { p_vegas->EndOptimize(); } 
    void   WriteOut(std::string pId) { p_vegas->WriteOut(pId); } 
    void   ReadIn(std::string pId)   { p_vegas->ReadIn(pId); } 
    void   ISRInfo(int &,double &,double &);
    std::string ChID();
  };
}

extern "C" Single_Channel * Getter_C2_1(int nin,int nout,Flavour* fl,Integration_Info * const info) {
  return new C2_1(nin,nout,fl,info);
}

void C2_1::GeneratePoint(Vec4D * p,Cut_Data * cuts,double * _ran)
{
  double *ran = p_vegas->GeneratePoint(_ran);
  for(int i=0;i<m_rannum;i++) p_rans[i]=ran[i];
  Vec4D p23=p[0]+p[1];
  double s23_max = p23.Abs2();
  double s2 = p_ms[2];
  double s3 = p_ms[3];
  CE.Isotropic2Momenta(p23,s2,s3,p[2],p[3],ran[0],ran[1]);
}

void C2_1::GenerateWeight(Vec4D* p,Cut_Data * cuts)
{
  double wt = 1.;
  Vec4D p23=p[0]+p[1];
  double s23_max = p23.Abs2();
  double s2 = p_ms[2];
  double s3 = p_ms[3];
  if (m_kI_2_3.Weight()==ATOOLS::UNDEFINED_WEIGHT)
    m_kI_2_3<<CE.Isotropic2Weight(p[2],p23-p[2],m_kI_2_3[0],m_kI_2_3[1]);
  wt *= m_kI_2_3.Weight();

  p_rans[0]= m_kI_2_3[0];
  p_rans[1]= m_kI_2_3[1];
  double vw = p_vegas->GenerateWeight(p_rans);
  if (wt!=0.) wt = vw/wt/pow(2.*M_PI,2*3.-4.);

  m_weight = wt;
}

C2_1::C2_1(int nin,int nout,Flavour* fl,Integration_Info * const info)
       : Single_Channel(nin,nout,fl)
{
  Settings& s = Settings::GetMainSettings();
  m_name = std::string("C2_1");
  m_rannum = 2;
  p_rans  = new double[m_rannum];
  m_salpha = s["SCHANNEL_ALPHA"].Get<double>();
  m_thexp = s["THRESHOLD_EXPONENT"].Get<double>();
  m_kI_2_3.Assign(std::string("I_2_3"),2,0,info);
  m_kZR23_91.Assign(std::string("ZR23_91"),2,0,info);
  p_vegas = new Vegas(m_rannum,100,m_name);
}

C2_1::~C2_1()
{
  delete p_vegas;
}

void C2_1::ISRInfo(int & type,double & mass,double & width)
{
  type  = 1;
  mass  = Flavour((kf_code)(23)).Mass();
  width = Flavour((kf_code)(23)).Width();
}

void C2_1::AddPoint(double Value)
{
  Single_Channel::AddPoint(Value);
  p_vegas->AddPoint(Value,p_rans);
}
std::string C2_1::ChID()
{
  return std::string("CGND$I_2_3$ZR23_91$");
}
